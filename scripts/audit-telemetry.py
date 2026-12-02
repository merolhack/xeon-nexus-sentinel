#!/usr/bin/env python3
"""Read-only weekly telemetry auditor for Xeon-Nexus-Sentinel (Python stdlib)."""

from __future__ import annotations

import argparse
import json
import os
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List


def default_log_path() -> Path:
    override = os.environ.get("AGENT_TELEMETRY_LOG", "").strip()
    if override:
        return Path(override)
    base = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".local" / "state")
    return base / "Xeon-Nexus-Sentinel" / "logs" / "agent-telemetry.jsonl"


def load_entries(log_path: Path, days: int) -> List[Dict[str, Any]]:
    if not log_path.is_file():
        return []
    cutoff = datetime.now(timezone.utc) - timedelta(days=max(1, days))
    entries: List[Dict[str, Any]] = []
    for raw in log_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line:
            continue
        try:
            item = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(item, dict):
            continue
        ts_raw = item.get("timestamp")
        if isinstance(ts_raw, str):
            try:
                ts = datetime.fromisoformat(ts_raw.replace("Z", "+00:00"))
                if ts.tzinfo is None:
                    ts = ts.replace(tzinfo=timezone.utc)
                if ts < cutoff:
                    continue
            except ValueError:
                pass
        entries.append(item)
    return entries


def summarize(entries: List[Dict[str, Any]], days: int) -> Dict[str, Any]:
    by_provider: Dict[str, Dict[str, int]] = defaultdict(
        lambda: {"calls": 0, "ok": 0, "fail": 0, "in_tokens": 0, "out_tokens": 0, "retries": 0}
    )
    by_model: Dict[str, Dict[str, int]] = defaultdict(
        lambda: {"calls": 0, "in_tokens": 0, "out_tokens": 0}
    )
    by_category: Dict[str, Dict[str, int]] = defaultdict(
        lambda: {"calls": 0, "duration_ms": 0}
    )
    total_calls = len(entries)
    total_retries = 0
    total_truncated = 0
    quota_alerts = 0
    fallback_calls = 0
    line_range_calls = 0

    for item in entries:
        provider = str(item.get("provider") or "unknown")
        model = str(item.get("model") or "unknown")
        category = str(item.get("category") or "unknown")
        in_tok = int(item.get("est_in_tokens") or 0)
        out_tok = int(item.get("est_out_tokens") or 0)
        retries = int(item.get("retries") or 0)
        duration = int(item.get("duration_ms") or 0)
        ok = item.get("status") == "ok"

        p = by_provider[provider]
        p["calls"] += 1
        p["ok" if ok else "fail"] += 1
        p["in_tokens"] += in_tok
        p["out_tokens"] += out_tok
        p["retries"] += retries

        m = by_model[model]
        m["calls"] += 1
        m["in_tokens"] += in_tok
        m["out_tokens"] += out_tok

        c = by_category[category]
        c["calls"] += 1
        c["duration_ms"] += duration

        total_retries += retries
        if retries > 0:
            fallback_calls += 1
        if item.get("truncated"):
            total_truncated += 1
        if item.get("quota_alert"):
            quota_alerts += 1
        if item.get("has_line_range"):
            line_range_calls += 1

    fallback_rate_pct = round((fallback_calls / total_calls) * 100.0, 2) if total_calls else 0.0
    category_avg_ms = {
        k: round(v["duration_ms"] / v["calls"], 1) if v["calls"] else 0.0
        for k, v in sorted(by_category.items())
    }
    return {
        "days": days,
        "total_calls": total_calls,
        "fallback_rate_pct": fallback_rate_pct,
        "total_retries": total_retries,
        "total_truncated": total_truncated,
        "quota_alerts": quota_alerts,
        "line_range_calls": line_range_calls,
        "by_provider": dict(sorted(by_provider.items())),
        "by_model": dict(sorted(by_model.items())),
        "avg_latency_ms_by_category": category_avg_ms,
    }


def render_markdown(report: Dict[str, Any]) -> str:
    lines = [
        f"# Auditoría de Telemetría ({report['days']} días)",
        "",
        f"- **Total llamadas:** {report['total_calls']}",
        f"- **Tasa de fallback:** {report['fallback_rate_pct']}% ({report['total_retries']} reintentos)",
        f"- **Truncamientos:** {report['total_truncated']}",
        f"- **Alertas cuota <= 20%:** {report['quota_alerts']}",
        f"- **Llamadas con rango #L:** {report['line_range_calls']}",
        "",
        "## Por proveedor",
        "| Proveedor | Llamadas | OK | Fail | Tokens In | Tokens Out | Reintentos |",
        "| :--- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for prov, stats in report["by_provider"].items():
        lines.append(
            f"| `{prov}` | {stats['calls']} | {stats['ok']} | {stats['fail']} | "
            f"{stats['in_tokens']} | {stats['out_tokens']} | {stats['retries']} |"
        )
    lines.extend(["", "## Latencia media por categoría", "| Categoría | Latencia media (ms) |", "| :--- | ---: |"])
    for cat, avg_ms in report["avg_latency_ms_by_category"].items():
        lines.append(f"| `{cat}` | {avg_ms} |")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Audita agent-telemetry.jsonl en modo solo lectura.")
    parser.add_argument("--log", type=Path, default=default_log_path(), help="Ruta al archivo JSONL")
    parser.add_argument("--days", type=int, default=7, help="Ventana en días")
    parser.add_argument("--format", choices=("markdown", "json"), default="markdown")
    args = parser.parse_args()

    entries = load_entries(args.log, args.days)
    report = summarize(entries, args.days)
    if args.format == "json":
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(render_markdown(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
