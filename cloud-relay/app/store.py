"""
Almacén en memoria volátil de telemetría (Ring Buffer + mapa por nodo).
Diseñado para operar con consumo mínimo de RAM (<50 MB) sin base de datos externa.
"""

from collections import deque
from typing import Dict, Any, List, Optional
from datetime import datetime, timezone

MAX_HISTORY_ENTRIES = 100
MAX_NODES = 20


class TelemetryStore:
    def __init__(self, maxlen: int = MAX_HISTORY_ENTRIES, max_nodes: int = MAX_NODES):
        self._buffer: deque = deque(maxlen=maxlen)
        self._latest: Optional[Dict[str, Any]] = None
        self._by_node: Dict[str, Dict[str, Any]] = {}
        self._max_nodes = max_nodes

    def add(self, telemetry: Dict[str, Any]) -> None:
        now_iso = datetime.now(timezone.utc).isoformat()
        telemetry.setdefault("received_at", now_iso)
        telemetry["received_at"] = now_iso
        node = str(telemetry.get("node_name") or "unknown")[:64]
        telemetry["node_name"] = node
        if node not in self._by_node and len(self._by_node) >= self._max_nodes:
            # Reemplaza la entrada más antigua si se alcanza el tope.
            oldest = min(self._by_node, key=lambda k: self._by_node[k].get("received_at", ""))
            self._by_node.pop(oldest, None)
        self._by_node[node] = telemetry
        self._latest = telemetry
        self._buffer.append(telemetry)

    def seed_node(self, node: str, telemetry: Dict[str, Any]) -> None:
        """Precarga histórica desde Supabase al arrancar sin sobrescribir datos en vivo."""
        node_key = node[:64]
        if node_key in self._by_node:
            return
        if len(self._by_node) >= self._max_nodes:
            return
        telemetry["node_name"] = node_key
        telemetry["hydrated"] = True
        self._by_node[node_key] = telemetry
        if self._latest is None:
            self._latest = telemetry

    def get_latest(self) -> Optional[Dict[str, Any]]:
        return self._latest

    def get_by_node(self) -> Dict[str, Dict[str, Any]]:
        return dict(self._by_node)

    def get_history(self) -> List[Dict[str, Any]]:
        return list(self._buffer)

    def count(self) -> int:
        return len(self._buffer)


store = TelemetryStore()


class DeviceMetricsStore:
    """Última métrica de tráfico de contenedores y MystNodes por dispositivo (memoria volátil)."""

    MAX_DEVICES = 20

    def __init__(self):
        self._latest: Dict[str, Dict[str, Any]] = {}

    def set(self, device: str, payload: Dict[str, Any]) -> None:
        if device not in self._latest and len(self._latest) >= self.MAX_DEVICES:
            raise ValueError("Límite de dispositivos alcanzado")
        payload["received_at"] = datetime.now(timezone.utc).isoformat()
        payload.pop("hydrated", None)
        self._latest[device] = payload

    def seed_device(self, device: str, payload: Dict[str, Any]) -> None:
        """Precarga histórica desde Supabase al arrancar sin sobrescribir datos en vivo."""
        dev_key = device[:64]
        if dev_key in self._latest or len(self._latest) >= self.MAX_DEVICES:
            return
        payload["hydrated"] = True
        self._latest[dev_key] = payload

    def all(self) -> Dict[str, Dict[str, Any]]:
        return dict(self._latest)


metrics_store = DeviceMetricsStore()


class AiUsageStore:
    """Agregados horarios recientes de llamadas LLM (memoria volátil, cero prompts)."""

    MAX_BUCKETS = 400

    def __init__(self) -> None:
        self._buckets: Dict[str, Dict[str, Any]] = {}

    def upsert(self, row: Dict[str, Any]) -> None:
        hour_bucket = str(row.get("hour_bucket") or "")[:40]
        alias = str(row.get("alias") or "unknown")[:96]
        if not hour_bucket or not alias:
            return
        key = f"{hour_bucket}|{alias}"
        if key not in self._buckets and len(self._buckets) >= self.MAX_BUCKETS:
            oldest = min(self._buckets, key=lambda k: self._buckets[k].get("hour_bucket", ""))
            self._buckets.pop(oldest, None)
        entry = dict(row)
        entry["hour_bucket"] = hour_bucket
        entry["alias"] = alias
        entry["updated_at"] = datetime.now(timezone.utc).isoformat()
        self._buckets[key] = entry

    def recent(self, alias: Optional[str] = None, limit: int = 200) -> List[Dict[str, Any]]:
        rows = list(self._buckets.values())
        if alias:
            rows = [r for r in rows if r.get("alias") == alias]
        rows.sort(key=lambda r: (r.get("hour_bucket", ""), r.get("alias", "")), reverse=True)
        return rows[:limit]


ai_usage_store = AiUsageStore()


class AgentRunsStore:
    """Bitácora reciente de ejecuciones dsh / orchestrate-feature.py (memoria volátil)."""

    MAX_RUNS = 200

    def __init__(self) -> None:
        self._runs: Dict[str, Dict[str, Any]] = {}

    def upsert(self, row: Dict[str, Any]) -> None:
        run_id = str(row.get("run_id") or "")[:96]
        if not run_id:
            return
        if run_id not in self._runs and len(self._runs) >= self.MAX_RUNS:
            oldest = min(self._runs, key=lambda k: self._runs[k].get("updated_at", ""))
            self._runs.pop(oldest, None)
        entry = dict(row)
        entry["run_id"] = run_id
        entry["updated_at"] = datetime.now(timezone.utc).isoformat()
        self._runs[run_id] = entry

    def recent(self, limit: int = 50) -> List[Dict[str, Any]]:
        rows = list(self._runs.values())
        rows.sort(key=lambda r: r.get("started_at") or r.get("updated_at", ""), reverse=True)
        return rows[:limit]


agent_runs_store = AgentRunsStore()
