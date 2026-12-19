"""
Cliente REST ligero para persistencia de agregados en Supabase (solo stdlib).
No requiere supabase-py ni drivers Postgres: mantiene el relay por debajo de 70 MB RAM.
Soporta claves nuevas (sb_secret_...) y legacy JWT (service_role).
"""

import json
import os
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple


class SupabaseTelemetryClient:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._last_container_sync: Dict[Tuple[str, str], Tuple[float, str, str]] = {}
        self._last_myst_sync: Dict[str, Tuple[float, str, str]] = {}
        self._hourly: Dict[Tuple[str, str], Dict[str, Any]] = {}
        self._last_hourly_flush: Dict[Tuple[str, str], float] = {}

    def _config(self) -> Tuple[str, str, int, int]:
        url = os.environ.get("SUPABASE_URL", "").strip().rstrip("/")
        key = (
            os.environ.get("SUPABASE_SECRET_KEY", "").strip()
            or os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "").strip()
        )
        interval = int(os.environ.get("SUPABASE_SYNC_INTERVAL_SEC", "300"))
        tz_offset = int(os.environ.get("DAY_UTC_OFFSET_HOURS", "-6"))
        return url, key, max(interval, 10), tz_offset

    def is_enabled(self) -> bool:
        url, key, _, _ = self._config()
        return bool(url and key)

    def _is_jwt(self, key: str) -> bool:
        return key.startswith("eyJ") and key.count(".") == 2

    def _headers(self, key: str, prefer: Optional[str] = None) -> Dict[str, str]:
        headers = {
            "apikey": key,
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        # Las claves nuevas sb_secret_... no son JWT; no deben ir en Authorization: Bearer.
        if self._is_jwt(key):
            headers["Authorization"] = f"Bearer {key}"
        if prefer:
            headers["Prefer"] = prefer
        return headers

    def _request(
        self,
        method: str,
        path: str,
        body: Any = None,
        prefer: Optional[str] = None,
        timeout: float = 5.0,
    ) -> Any:
        url, key, _, _ = self._config()
        if not url or not key:
            return None
        data = json.dumps(body).encode("utf-8") if body is not None else None
        req = urllib.request.Request(
            f"{url}{path}",
            data=data,
            headers=self._headers(key, prefer=prefer),
            method=method,
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="ignore")
            return json.loads(raw) if raw else None

    def _local_day(self, ts: int, tz_offset_hours: int) -> str:
        dt = datetime.fromtimestamp(ts, tz=timezone.utc) if ts > 0 else datetime.now(timezone.utc)
        return (dt + timedelta(hours=tz_offset_hours)).strftime("%Y-%m-%d")

    def sync_container_metrics(
        self,
        device: str,
        timestamp: int,
        containers: Dict[str, Dict[str, Any]],
    ) -> bool:
        if not self.is_enabled() or not containers:
            return False

        _, _, interval, tz_offset = self._config()
        day = self._local_day(timestamp, tz_offset)
        now_mono = time.monotonic()
        now_iso = datetime.now(timezone.utc).isoformat()
        rows: List[Dict[str, Any]] = []

        with self._lock:
            for name, stats in containers.items():
                cname = name[:64]
                status_val = str(stats.get("status", "unknown"))[:32]
                key = (device, cname)
                prev = self._last_container_sync.get(key)
                if prev is not None:
                    prev_mono, prev_day, prev_status = prev
                    if (
                        prev_day == day
                        and prev_status == status_val
                        and (now_mono - prev_mono) < interval
                    ):
                        continue
                rows.append(
                    {
                        "day": day,
                        "device": device,
                        "container": cname,
                        "status": status_val,
                        "rx_bytes_today": max(int(stats.get("rx_today", 0)), 0),
                        "tx_bytes_today": max(int(stats.get("tx_today", 0)), 0),
                        "rx_bytes_total": max(int(stats.get("rx_bytes", 0)), 0),
                        "tx_bytes_total": max(int(stats.get("tx_bytes", 0)), 0),
                        "updated_at": now_iso,
                    }
                )

        if not rows:
            return False

        try:
            self._request(
                "POST",
                "/rest/v1/container_traffic_daily?on_conflict=day,device,container",
                body=rows,
                prefer="resolution=merge-duplicates,return=minimal",
            )
            with self._lock:
                for row in rows:
                    self._last_container_sync[(row["device"], row["container"])] = (
                        now_mono,
                        row["day"],
                        row["status"],
                    )
            return True
        except Exception as exc:
            print(f"[SUPABASE] error sync container_traffic_daily: {type(exc).__name__}", file=sys.stderr)
            return False

    def record_server_telemetry(self, payload: Dict[str, Any]) -> bool:
        if not self.is_enabled():
            return False

        _, _, interval, _ = self._config()
        node = str(payload.get("node_name", "hp-ml150-g6"))[:64]
        now_dt = datetime.now(timezone.utc)
        hour_bucket = now_dt.replace(minute=0, second=0, microsecond=0).isoformat()
        now_mono = time.monotonic()

        cpu_pct = payload.get("cpu", {}).get("percent")
        mem_pct = payload.get("memory", {}).get("percent")
        temps = payload.get("temperatures") or []
        temp_vals = [float(t["celsius"]) for t in temps if isinstance(t, dict) and t.get("celsius") is not None]
        temp_max = max(temp_vals) if temp_vals else None
        ai_active = 1 if payload.get("ai", {}).get("active") else 0
        mining_obj = payload.get("mining", {}) or {}
        mining_active = 1 if mining_obj.get("active") else 0
        hashrate = max(float(mining_obj.get("hashrate", 0.0) or 0.0), 0.0)

        to_flush: List[Dict[str, Any]] = []
        flush_keys: List[Tuple[str, str]] = []

        with self._lock:
            # Si cambió de hora para este nodo, vaciar la cubeta anterior antes de descartarla.
            stale_keys = [k for k in self._hourly if k[0] == node and k[1] != hour_bucket]
            for sk in stale_keys:
                to_flush.append(self._build_hourly_row(sk[0], sk[1], self._hourly.pop(sk)))
                self._last_hourly_flush.pop(sk, None)

            acc_key = (node, hour_bucket)
            acc = self._hourly.get(acc_key)
            if acc is None:
                acc = {
                    "samples": 0,
                    "cpu_sum": 0.0,
                    "cpu_n": 0,
                    "cpu_max": None,
                    "mem_sum": 0.0,
                    "mem_n": 0,
                    "mem_max": None,
                    "temp_max": None,
                    "ai_active": 0,
                    "mining_active": 0,
                    "hashrate_sum": 0.0,
                }
                self._hourly[acc_key] = acc

            acc["samples"] += 1
            if cpu_pct is not None:
                c = max(0.0, min(100.0, float(cpu_pct)))
                acc["cpu_sum"] += c
                acc["cpu_n"] += 1
                acc["cpu_max"] = c if acc["cpu_max"] is None else max(acc["cpu_max"], c)
            if mem_pct is not None:
                m = max(0.0, min(100.0, float(mem_pct)))
                acc["mem_sum"] += m
                acc["mem_n"] += 1
                acc["mem_max"] = m if acc["mem_max"] is None else max(acc["mem_max"], m)
            if temp_max is not None:
                acc["temp_max"] = temp_max if acc["temp_max"] is None else max(acc["temp_max"], temp_max)
            acc["ai_active"] += ai_active
            acc["mining_active"] += mining_active
            acc["hashrate_sum"] += hashrate

            last_flush = self._last_hourly_flush.get(acc_key, 0.0)
            if (now_mono - last_flush) >= interval or acc["samples"] == 1:
                to_flush.append(self._build_hourly_row(node, hour_bucket, acc))
                flush_keys.append(acc_key)

        if not to_flush:
            return False

        try:
            self._request(
                "POST",
                "/rest/v1/server_telemetry_hourly?on_conflict=hour_bucket,node_name",
                body=to_flush,
                prefer="resolution=merge-duplicates,return=minimal",
            )
            with self._lock:
                for fk in flush_keys:
                    self._last_hourly_flush[fk] = now_mono
            return True
        except Exception as exc:
            print(f"[SUPABASE] error sync server_telemetry_hourly: {type(exc).__name__}", file=sys.stderr)
            return False

    def _build_hourly_row(self, node: str, hour_bucket: str, acc: Dict[str, Any]) -> Dict[str, Any]:
        samples = max(int(acc["samples"]), 1)
        return {
            "hour_bucket": hour_bucket,
            "node_name": node,
            "samples_count": samples,
            "cpu_avg": round(acc["cpu_sum"] / acc["cpu_n"], 2) if acc["cpu_n"] > 0 else None,
            "cpu_max": round(acc["cpu_max"], 2) if acc["cpu_max"] is not None else None,
            "mem_percent_avg": round(acc["mem_sum"] / acc["mem_n"], 2) if acc["mem_n"] > 0 else None,
            "mem_percent_max": round(acc["mem_max"], 2) if acc["mem_max"] is not None else None,
            "temp_max_c": round(acc["temp_max"], 2) if acc["temp_max"] is not None else None,
            "ai_active_samples": int(acc["ai_active"]),
            "mining_active_samples": int(acc["mining_active"]),
            "mining_hashrate_avg": round(acc["hashrate_sum"] / samples, 2),
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }

    def get_container_history(self, days: int = 30, device: Optional[str] = None) -> List[Dict[str, Any]]:
        if not self.is_enabled():
            return []
        _, _, _, tz_offset = self._config()
        bounded_days = max(1, min(int(days), 365))
        cutoff = (
            datetime.now(timezone.utc) + timedelta(hours=tz_offset) - timedelta(days=bounded_days - 1)
        ).strftime("%Y-%m-%d")
        params = {
            "select": "day,device,container,status,rx_bytes_today,tx_bytes_today,rx_bytes_total,tx_bytes_total,updated_at",
            "day": f"gte.{cutoff}",
            "order": "day.desc,device.asc,container.asc",
            "limit": "500",
        }
        if device:
            params["device"] = f"eq.{device[:64]}"
        query = urllib.parse.urlencode(params)
        data = self._request("GET", f"/rest/v1/container_traffic_daily?{query}")
        return data if isinstance(data, list) else []

    def sync_myst_metrics(
        self,
        device: str,
        timestamp: int,
        myst: Optional[Dict[str, Any]],
    ) -> bool:
        if not self.is_enabled() or not myst:
            return False

        _, _, interval, tz_offset = self._config()
        day = self._local_day(timestamp, tz_offset)
        status_val = str(myst.get("status", "unknown"))[:32]
        now_mono = time.monotonic()

        with self._lock:
            prev = self._last_myst_sync.get(device)
            if prev is not None:
                prev_mono, prev_day, prev_status = prev
                if (
                    prev_day == day
                    and prev_status == status_val
                    and (now_mono - prev_mono) < interval
                ):
                    return False

        row = {
            "day": day,
            "device": device[:64],
            "status": status_val,
            "version": (str(myst["version"])[:32] if myst.get("version") else None),
            "uptime_s": max(int(myst.get("uptime_s") or 0), 0),
            "monitoring_status": (
                str(myst["monitoring_status"])[:32] if myst.get("monitoring_status") else None
            ),
            "services_running": max(int(myst.get("services_running") or 0), 0),
            "services_total": max(int(myst.get("services_total") or 0), 0),
            "earnings_total_myst": myst.get("earnings_total_myst"),
            "earnings_claimable_myst": myst.get("earnings_claimable_myst"),
            "earnings_30d_myst": myst.get("earnings_30d_myst"),
            "sessions_count_30d": myst.get("sessions_count_30d"),
            "bytes_received_30d": myst.get("bytes_received_30d"),
            "bytes_sent_30d": myst.get("bytes_sent_30d"),
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }

        try:
            self._request(
                "POST",
                "/rest/v1/myst_node_daily?on_conflict=day,device",
                body=[row],
                prefer="resolution=merge-duplicates,return=minimal",
            )
            with self._lock:
                self._last_myst_sync[device] = (now_mono, day, status_val)
            return True
        except Exception as exc:
            print(f"[SUPABASE] error sync myst_node_daily: {type(exc).__name__}", file=sys.stderr)
            return False

    def get_myst_history(self, days: int = 30, device: Optional[str] = None) -> List[Dict[str, Any]]:
        if not self.is_enabled():
            return []
        _, _, _, tz_offset = self._config()
        bounded_days = max(1, min(int(days), 365))
        cutoff = (
            datetime.now(timezone.utc) + timedelta(hours=tz_offset) - timedelta(days=bounded_days - 1)
        ).strftime("%Y-%m-%d")
        params = {
            "select": "day,device,status,version,uptime_s,monitoring_status,services_running,services_total,earnings_total_myst,earnings_claimable_myst,earnings_30d_myst,sessions_count_30d,bytes_received_30d,bytes_sent_30d,updated_at",
            "day": f"gte.{cutoff}",
            "order": "day.desc,device.asc",
            "limit": "500",
        }
        if device:
            params["device"] = f"eq.{device[:64]}"
        query = urllib.parse.urlencode(params)
        data = self._request("GET", f"/rest/v1/myst_node_daily?{query}")
        return data if isinstance(data, list) else []

    def hydrate_latest(self, telemetry_store: Any, dev_metrics_store: Any) -> Dict[str, int]:
        """Hidrata almacenes en memoria desde Supabase al iniciar (cold start / deploy)."""
        counts = {"devices": 0, "nodes": 0}
        if not self.is_enabled():
            return counts

        # 1) Contenedores + MystNodes (últimos 7 días)
        try:
            container_rows = self.get_container_history(days=7)
            devices: Dict[str, Dict[str, Any]] = {}
            for r in container_rows:
                dev = r.get("device")
                cname = r.get("container")
                if not dev or not cname:
                    continue
                entry = devices.setdefault(
                    dev,
                    {
                        "device": dev,
                        "timestamp": 0,
                        "received_at": r.get("updated_at"),
                        "containers": {},
                    },
                )
                # container_rows viene ordenado por day desc: conservar la muestra más reciente.
                if cname not in entry["containers"]:
                    entry["containers"][cname] = {
                        "status": r.get("status", "unknown"),
                        "rx_bytes": int(r.get("rx_bytes_total") or 0),
                        "tx_bytes": int(r.get("tx_bytes_total") or 0),
                        "rx_today": int(r.get("rx_bytes_today") or 0),
                        "tx_today": int(r.get("tx_bytes_today") or 0),
                    }
                    if r.get("updated_at") and (
                        not entry["received_at"] or r["updated_at"] > entry["received_at"]
                    ):
                        entry["received_at"] = r["updated_at"]

            myst_rows = self.get_myst_history(days=7)
            seen_myst = set()
            for m in myst_rows:
                dev = m.get("device")
                if not dev or dev in seen_myst:
                    continue
                seen_myst.add(dev)
                entry = devices.setdefault(
                    dev,
                    {
                        "device": dev,
                        "timestamp": 0,
                        "received_at": m.get("updated_at"),
                        "containers": {},
                    },
                )
                entry["myst"] = {
                    "status": m.get("status", "unknown"),
                    "version": m.get("version"),
                    "uptime": None,
                    "uptime_s": int(m.get("uptime_s") or 0),
                    "monitoring_status": m.get("monitoring_status"),
                    "services_running": int(m.get("services_running") or 0),
                    "services_total": int(m.get("services_total") or 0),
                    "authenticated": m.get("earnings_total_myst") is not None,
                    "earnings_total_myst": (
                        float(m["earnings_total_myst"]) if m.get("earnings_total_myst") is not None else None
                    ),
                    "earnings_claimable_myst": (
                        float(m["earnings_claimable_myst"])
                        if m.get("earnings_claimable_myst") is not None
                        else None
                    ),
                    "earnings_30d_myst": (
                        float(m["earnings_30d_myst"]) if m.get("earnings_30d_myst") is not None else None
                    ),
                    "sessions_count_30d": m.get("sessions_count_30d"),
                    "bytes_received_30d": m.get("bytes_received_30d"),
                    "bytes_sent_30d": m.get("bytes_sent_30d"),
                }

            for dev, payload in devices.items():
                dev_metrics_store.seed_device(dev, payload)
                counts["devices"] += 1
        except Exception as exc:
            print(f"[SUPABASE] hydrate devices error: {type(exc).__name__}", file=sys.stderr)

        # 2) Nodos de servidor (últimos 7 días)
        try:
            node_rows = self.get_server_history(hours=24 * 7)
            seen_nodes = set()
            for row in node_rows:
                node = row.get("node_name")
                if not node or node in seen_nodes:
                    continue
                seen_nodes.add(node)
                telemetry_store.seed_node(
                    node,
                    {
                        "node_name": node,
                        "timestamp": row.get("hour_bucket"),
                        "received_at": row.get("updated_at") or row.get("hour_bucket"),
                        "cpu": {"percent": float(row.get("cpu_avg") or 0.0), "cores_count": 0},
                        "memory": {
                            "total_mb": 0,
                            "used_mb": 0,
                            "free_mb": 0,
                            "percent": float(row.get("mem_percent_avg") or 0.0),
                        },
                        "temperatures": (
                            [{"label": "Max 1h", "celsius": float(row["temp_max_c"])}]
                            if row.get("temp_max_c") is not None
                            else []
                        ),
                        "ai": {
                            "active": int(row.get("ai_active_samples") or 0) > 0,
                            "status": "offline",
                            "model": None,
                            "tok_s": 0.0,
                            "ttft_ms": 0,
                        },
                        "mining": {
                            "active": int(row.get("mining_active_samples") or 0) > 0,
                            "status": "offline",
                            "hashrate": float(row.get("mining_hashrate_avg") or 0.0),
                            "threads": 0,
                            "accepted": 0,
                        },
                        "network": {"cockpit_port": 9090, "ilo_status": "unknown"},
                    },
                )
                counts["nodes"] += 1
        except Exception as exc:
            print(f"[SUPABASE] hydrate nodes error: {type(exc).__name__}", file=sys.stderr)

        return counts

    def get_server_history(self, hours: int = 168, node_name: Optional[str] = None) -> List[Dict[str, Any]]:
        if not self.is_enabled():
            return []
        bounded_hours = max(1, min(int(hours), 24 * 90))
        cutoff = (datetime.now(timezone.utc) - timedelta(hours=bounded_hours)).isoformat()
        params = {
            "select": "hour_bucket,node_name,samples_count,cpu_avg,cpu_max,mem_percent_avg,mem_percent_max,temp_max_c,ai_active_samples,mining_active_samples,mining_hashrate_avg,updated_at",
            "hour_bucket": f"gte.{cutoff}",
            "order": "hour_bucket.desc",
            "limit": "500",
        }
        if node_name:
            params["node_name"] = f"eq.{node_name[:64]}"
        query = urllib.parse.urlencode(params)
        data = self._request("GET", f"/rest/v1/server_telemetry_hourly?{query}")
        return data if isinstance(data, list) else []

    def sync_llm_usage(self, buckets: List[Dict[str, Any]]) -> bool:
        """Persiste agregados horarios de llamadas LLM (sin prompts ni secretos)."""
        if not self.is_enabled() or not buckets:
            return False
        now_iso = datetime.now(timezone.utc).isoformat()
        rows: List[Dict[str, Any]] = []
        for item in buckets[:100]:
            hour_bucket = str(item.get("hour_bucket") or "").strip()
            alias = str(item.get("alias") or "").strip()[:96]
            if not hour_bucket or not alias:
                continue
            rows.append(
                {
                    "hour_bucket": hour_bucket,
                    "alias": alias,
                    "requests": max(int(item.get("requests", 0)), 0),
                    "ok_count": max(int(item.get("ok_count", 0)), 0),
                    "error_count": max(int(item.get("error_count", 0)), 0),
                    "count_429": max(int(item.get("count_429", 0)), 0),
                    "prompt_tokens": max(int(item.get("prompt_tokens", 0)), 0),
                    "cached_tokens": max(int(item.get("cached_tokens", 0)), 0),
                    "completion_tokens": max(int(item.get("completion_tokens", 0)), 0),
                    "p50_latency_ms": max(int(item.get("p50_latency_ms", 0)), 0),
                    "p95_latency_ms": max(int(item.get("p95_latency_ms", 0)), 0),
                    "updated_at": now_iso,
                }
            )
        if not rows:
            return False
        try:
            self._request(
                "POST",
                "/rest/v1/llm_usage_hourly?on_conflict=hour_bucket,alias",
                body=rows,
                prefer="resolution=merge-duplicates,return=minimal",
            )
            return True
        except Exception as exc:
            print(f"[SUPABASE] error sync llm_usage_hourly: {type(exc).__name__}", file=sys.stderr)
            return False

    def get_llm_usage_history(
        self, hours: int = 24, alias: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        if not self.is_enabled():
            return []
        bounded_hours = max(1, min(int(hours), 24 * 90))
        cutoff = (datetime.now(timezone.utc) - timedelta(hours=bounded_hours)).isoformat()
        params = {
            "select": "hour_bucket,alias,requests,ok_count,error_count,count_429,prompt_tokens,cached_tokens,completion_tokens,p50_latency_ms,p95_latency_ms,updated_at",
            "hour_bucket": f"gte.{cutoff}",
            "order": "hour_bucket.desc",
            "limit": "500",
        }
        if alias:
            params["alias"] = f"eq.{alias[:96]}"
        query = urllib.parse.urlencode(params)
        data = self._request("GET", f"/rest/v1/llm_usage_hourly?{query}")
        return data if isinstance(data, list) else []

    def sync_agent_runs(self, runs: List[Dict[str, Any]]) -> bool:
        """Persiste metadatos de ejecuciones dsh / orchestrate-feature.py."""
        if not self.is_enabled() or not runs:
            return False
        now_iso = datetime.now(timezone.utc).isoformat()
        rows: List[Dict[str, Any]] = []
        for item in runs[:100]:
            run_id = str(item.get("run_id") or "").strip()[:96]
            if not run_id:
                continue
            changed = item.get("changed_files") or []
            if not isinstance(changed, list):
                changed = []
            rows.append(
                {
                    "run_id": run_id,
                    "source": str(item.get("source") or "dsh")[:32],
                    "repo": str(item.get("repo") or "unknown")[:128],
                    "task_id": str(item["task_id"])[:64] if item.get("task_id") else None,
                    "status": str(item.get("status") or "unknown")[:32],
                    "elapsed_s": float(item["elapsed_s"]) if item.get("elapsed_s") is not None else None,
                    "changed_files": [str(f)[:160] for f in changed[:50]],
                    "model": str(item["model"])[:96] if item.get("model") else None,
                    "started_at": item.get("started_at") or None,
                    "updated_at": now_iso,
                }
            )
        if not rows:
            return False
        try:
            self._request(
                "POST",
                "/rest/v1/agent_runs?on_conflict=run_id",
                body=rows,
                prefer="resolution=merge-duplicates,return=minimal",
            )
            return True
        except Exception as exc:
            print(f"[SUPABASE] error sync agent_runs: {type(exc).__name__}", file=sys.stderr)
            return False

    def get_agent_runs(self, limit: int = 20) -> List[Dict[str, Any]]:
        if not self.is_enabled():
            return []
        bounded = max(1, min(int(limit), 100))
        params = {
            "select": "run_id,source,repo,task_id,status,elapsed_s,changed_files,model,started_at,updated_at",
            "order": "started_at.desc.nullslast,updated_at.desc",
            "limit": str(bounded),
        }
        query = urllib.parse.urlencode(params)
        data = self._request("GET", f"/rest/v1/agent_runs?{query}")
        return data if isinstance(data, list) else []


supabase_client = SupabaseTelemetryClient()
