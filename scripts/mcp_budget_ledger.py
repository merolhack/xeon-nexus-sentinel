#!/usr/bin/env python3
"""Read-only MCP & AI budget telemetry ledger for Xeon-Nexus-Sentinel (Python 3.8+ stdlib)."""

from __future__ import annotations

import argparse
import json
import math
import os
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple


SENSITIVE_CATEGORIES = frozenset(
    {"secretos_offline", "secrets", "secret", "offline", "sensitive"}
)
NON_FAIL_STATUSES = frozenset({"ok", "success"})
ROUTED_STATUSES = frozenset({"routed"})


def repo_root() -> Path:
    return Path(__file__).resolve().parent.parent


def default_local_log() -> Path:
    return repo_root() / ".metrics" / "ai_telemetry.jsonl"


def default_global_log() -> Path:
    override = os.environ.get("AGENT_TELEMETRY_LOG", "").strip()
    if override:
        return Path(override)
    if os.name == "nt":
        base = Path(os.environ.get("LOCALAPPDATA") or (Path.home() / "AppData" / "Local"))
        return base / "Xeon-Nexus-Sentinel" / "logs" / "agent-telemetry.jsonl"
    wsl_path = Path("/mnt/c/Users/lenin/AppData/Local/Xeon-Nexus-Sentinel/logs/agent-telemetry.jsonl")
    if wsl_path.exists() or wsl_path.parent.exists():
        return wsl_path
    return Path.home() / ".local" / "state" / "Xeon-Nexus-Sentinel" / "logs" / "agent-telemetry.jsonl"


def parse_timestamp(raw: Any) -> Optional[datetime]:
    if not isinstance(raw, str) or not raw.strip():
        return None
    try:
        dt = datetime.fromisoformat(raw.strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def load_jsonl(path: Path, cutoff: Optional[datetime], source_name: str) -> Tuple[List[Dict[str, Any]], int]:
    if not path.is_file():
        return [], 0
    entries: List[Dict[str, Any]] = []
    malformed = 0
    with path.open("r", encoding="utf-8", errors="replace") as handle:
        for raw_line in handle:
            line = raw_line.strip()
            if not line:
                continue
            try:
                item = json.loads(line)
            except json.JSONDecodeError:
                malformed += 1
                continue
            if not isinstance(item, dict):
                malformed += 1
                continue
            if cutoff is not None:
                ts = parse_timestamp(item.get("timestamp") or item.get("ts"))
                if ts is not None and ts < cutoff:
                    continue
            item["_source"] = source_name
            entries.append(item)
    return entries, malformed


def percentile(values: Iterable[float], pct: float) -> float:
    ordered = sorted(values)
    if not ordered:
        return 0.0
    if len(ordered) == 1:
        return float(ordered[0])
    rank = (pct / 100.0) * (len(ordered) - 1)
    low = math.floor(rank)
    high = math.ceil(rank)
    if low == high:
        return float(ordered[low])
    weight = rank - low
    return float(ordered[low] * (1.0 - weight) + ordered[high] * weight)


def safe_int(value: Any, default: int = 0) -> int:
    if value is None or isinstance(value, bool):
        return default
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def safe_float(value: Any) -> Optional[float]:
    if value is None or isinstance(value, bool):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def classify_status(item: Dict[str, Any]) -> str:
    raw_status = item.get("status")
    if isinstance(raw_status, str) and raw_status.strip():
        norm = raw_status.strip().lower()
        if norm in NON_FAIL_STATUSES:
            return "ok"
        if norm in ROUTED_STATUSES:
            return "routed"
        return "fail"
    if "ok" in item:
        return "ok" if bool(item.get("ok")) else "fail"
    return "ok"


def is_sensitive_task(item: Dict[str, Any]) -> bool:
    if item.get("sensitive") is True:
        return True
    category = str(item.get("category") or item.get("task_type") or "").strip().lower()
    return category in SENSITIVE_CATEGORIES


def summarize(entries: List[Dict[str, Any]], days: int, sources: Dict[str, Dict[str, Any]]) -> Dict[str, Any]:
    by_provider: Dict[str, Dict[str, Any]] = defaultdict(
        lambda: {
            "calls": 0,
            "ok": 0,
            "routed": 0,
            "fail": 0,
            "in_tokens": 0,
            "out_tokens": 0,
            "durations_ms": [],
            "quotas": [],
        }
    )

    quota_alerts: List[Dict[str, Any]] = []
    non_sensitive_total = 0
    non_sensitive_ollama = 0

    for item in entries:
        provider = str(item.get("provider") or "unknown").strip() or "unknown"
        calls = max(1, safe_int(item.get("calls"), 1))
        in_tok = safe_int(item.get("est_in_tokens", item.get("input_tokens")), 0)
        out_tok = safe_int(item.get("est_out_tokens", item.get("output_tokens")), 0)
        duration = safe_float(item.get("duration_ms", item.get("latency_ms")))
        quota_pct = safe_float(item.get("quota_remaining_pct"))
        quota_flag = bool(item.get("quota_alert"))
        status_kind = classify_status(item)

        stats = by_provider[provider]
        stats["calls"] += calls
        stats[status_kind] += calls
        stats["in_tokens"] += in_tok
        stats["out_tokens"] += out_tok
        if duration is not None and duration >= 0:
            stats["durations_ms"].append(duration)
        if quota_pct is not None:
            stats["quotas"].append(quota_pct)

        if quota_flag or (quota_pct is not None and quota_pct <= 20.0):
            quota_alerts.append(
                {
                    "provider": provider,
                    "model": str(item.get("model") or "unknown"),
                    "quota_remaining_pct": quota_pct,
                    "timestamp": item.get("timestamp"),
                }
            )

        if not is_sensitive_task(item):
            non_sensitive_total += calls
            if provider == "ollama-local":
                non_sensitive_ollama += calls

    provider_rows: Dict[str, Dict[str, Any]] = {}
    stability_alerts: List[Dict[str, Any]] = []

    for provider in sorted(by_provider):
        stats = by_provider[provider]
        calls = stats["calls"]
        fail_count = stats["fail"]
        fail_pct = round((fail_count / calls) * 100.0, 2) if calls else 0.0
        p95_ms = round(percentile(stats["durations_ms"], 95.0), 1) if stats["durations_ms"] else 0.0
        min_quota = round(min(stats["quotas"]), 2) if stats["quotas"] else None

        provider_rows[provider] = {
            "calls": calls,
            "ok": stats["ok"],
            "routed": stats["routed"],
            "fail": fail_count,
            "fail_pct": fail_pct,
            "in_tokens": stats["in_tokens"],
            "out_tokens": stats["out_tokens"],
            "p95_ms": p95_ms,
            "min_quota_pct": min_quota,
        }

        if calls >= 3 and fail_pct > 10.0:
            stability_alerts.append(
                {
                    "provider": provider,
                    "calls": calls,
                    "fail": fail_count,
                    "fail_pct": fail_pct,
                }
            )

    ollama_non_sensitive_pct = (
        round((non_sensitive_ollama / non_sensitive_total) * 100.0, 2)
        if non_sensitive_total
        else 0.0
    )
    routing_alert = non_sensitive_total > 0 and ollama_non_sensitive_pct > 25.0

    return {
        "days": days,
        "total_events": len(entries),
        "sources": sources,
        "by_provider": provider_rows,
        "quota_alerts_count": len(quota_alerts),
        "quota_alerts": quota_alerts,
        "stability_alerts": stability_alerts,
        "routing": {
            "non_sensitive_calls": non_sensitive_total,
            "ollama_non_sensitive_calls": non_sensitive_ollama,
            "ollama_non_sensitive_pct": ollama_non_sensitive_pct,
            "routing_alert": routing_alert,
        },
    }


def render_markdown(report: Dict[str, Any]) -> str:
    window_label = f"últimos {report['days']} días" if report["days"] > 0 else "histórico completo"
    lines: List[str] = [
        f"# MCP Budget Ledger ({window_label})",
        "",
        f"- **Eventos procesados:** {report['total_events']}",
        "- **Fuentes:**",
    ]
    for name, info in report["sources"].items():
        status = "OK" if info["exists"] else "no encontrada"
        lines.append(
            f"  - `{name}` (`{info['path']}`): {status} — {info['records']} registros"
            + (f" ({info['malformed']} malformados)" if info["malformed"] else "")
        )

    lines.extend(
        [
            "",
            "| Proveedor | Llamadas | OK | Fallos | Fallo % | Tokens In | Tokens Out | P95 (ms) | Cuota mín % |",
            "| :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
    )

    if not report["by_provider"]:
        lines.append("| *(sin registros)* | 0 | 0 | 0 | 0.0% | 0 | 0 | 0.0 | — |")
    else:
        for prov, row in report["by_provider"].items():
            quota_str = f"{row['min_quota_pct']}%" if row["min_quota_pct"] is not None else "—"
            lines.append(
                f"| `{prov}` | {row['calls']} | {row['ok']} | {row['fail']} | "
                f"{row['fail_pct']}% | {row['in_tokens']} | {row['out_tokens']} | "
                f"{row['p95_ms']} | {quota_str} |"
            )

    routing = report["routing"]
    lines.extend(
        [
            "",
            "## Alertas de Gobernanza",
            f"- **Alertas de cuota (≤ 20%):** {report['quota_alerts_count']}",
            f"- **Uso `ollama-local` en tareas no-sensibles:** {routing['ollama_non_sensitive_calls']}/{routing['non_sensitive_calls']} ({routing['ollama_non_sensitive_pct']}%)",
        ]
    )

    if report["stability_alerts"]:
        for alert in report["stability_alerts"]:
            lines.append(
                f"- **ALERTA ESTABILIDAD:** `{alert['provider']}` presenta {alert['fail_pct']}% de fallos "
                f"({alert['fail']}/{alert['calls']} llamadas ≥ 3)."
            )
    else:
        lines.append("- **Estabilidad:** Sin alertas (> 10% fallos con ≥ 3 llamadas).")

    if routing["routing_alert"]:
        lines.append(
            f"- **ALERTA ROUTING:** `ollama-local` concentra {routing['ollama_non_sensitive_pct']}% "
            "(> 25%) de tareas no-sensibles; revisar delegación hacia `groq-cloud` / `nvidia-nim`."
        )
    else:
        lines.append("- **Routing:** Dentro de umbral (ollama-local ≤ 25% en tareas no-sensibles).")

    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Resume telemetría MCP local y global en modo solo lectura.")
    parser.add_argument("--local-log", type=Path, default=default_local_log(), help="Ruta a .metrics/ai_telemetry.jsonl")
    parser.add_argument("--global-log", type=Path, default=default_global_log(), help="Ruta a agent-telemetry.jsonl")
    parser.add_argument("--days", type=int, default=7, help="Ventana en días (0 = todo el historial)")
    parser.add_argument("--summary-md", action="store_true", help="Imprime resumen en Markdown (predeterminado)")
    parser.add_argument("--json", action="store_true", help="Imprime salida en JSON")
    args = parser.parse_args()

    cutoff: Optional[datetime] = None
    if args.days > 0:
        cutoff = datetime.now(timezone.utc) - timedelta(days=args.days)

    local_entries, local_bad = load_jsonl(args.local_log, cutoff, "local")
    global_entries, global_bad = load_jsonl(args.global_log, cutoff, "global")

    sources = {
        "local": {
            "path": str(args.local_log),
            "exists": args.local_log.is_file(),
            "records": len(local_entries),
            "malformed": local_bad,
        },
        "global": {
            "path": str(args.global_log),
            "exists": args.global_log.is_file(),
            "records": len(global_entries),
            "malformed": global_bad,
        },
    }

    report = summarize(local_entries + global_entries, args.days, sources)

    if args.json and not args.summary_md:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(render_markdown(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
