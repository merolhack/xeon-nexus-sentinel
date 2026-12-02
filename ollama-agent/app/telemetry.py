import json
import os
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, Optional

QUOTA_ALERT_THRESHOLD_PCT = 20.0


def get_telemetry_log_path() -> Path:
    override = os.environ.get("AGENT_TELEMETRY_LOG", "").strip()
    if override:
        return Path(override)
    base = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".local" / "state")
    return base / "Xeon-Nexus-Sentinel" / "logs" / "agent-telemetry.jsonl"


def estimate_tokens(text: str) -> int:
    if not text:
        return 0
    return max(1, (len(text) + 3) // 4)


def elapsed_ms(start_monotonic: float) -> int:
    return int((time.monotonic() - start_monotonic) * 1000)


def record_telemetry(
    *,
    category: str,
    provider: str,
    model: str,
    est_in_tokens: int,
    est_out_tokens: int,
    duration_ms: int,
    status: str,
    calls: int = 1,
    retries: int = 0,
    truncated: bool = False,
    quota_remaining_pct: Optional[float] = None,
    stack: Optional[str] = None,
    has_line_range: bool = False,
) -> None:
    quota_alert = (
        quota_remaining_pct is not None
        and quota_remaining_pct <= QUOTA_ALERT_THRESHOLD_PCT
    )
    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "category": category,
        "provider": provider,
        "model": model,
        "calls": calls,
        "est_in_tokens": est_in_tokens,
        "est_out_tokens": est_out_tokens,
        "retries": retries,
        "truncated": truncated,
        "duration_ms": duration_ms,
        "status": status,
        "quota_remaining_pct": quota_remaining_pct,
        "quota_alert": quota_alert,
        "stack": stack,
        "has_line_range": has_line_range,
    }
    try:
        log_path = get_telemetry_log_path()
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with log_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry, ensure_ascii=False) + "\n")
    except OSError:
        pass


def summarize_telemetry(days: int = 7) -> Dict[str, Any]:
    """Summarize recent JSONL telemetry entries using stdlib only."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=max(1, days))
    log_path = get_telemetry_log_path()
    summary: Dict[str, Any] = {
        "days": max(1, days),
        "total_calls": 0,
        "ok_calls": 0,
        "fail_calls": 0,
        "est_in_tokens": 0,
        "est_out_tokens": 0,
        "retries": 0,
        "truncated": 0,
        "quota_alerts": 0,
        "lowest_quota_remaining_pct": None,
        "quota_alert_active": False,
        "quota_remaining_pct": None,
        "quota_alert": False,
        "latest_quota_by_provider": {},
        "by_provider": {},
        "by_category": {},
    }
    if not log_path.is_file():
        return summary

    try:
        lines = log_path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return summary

    for line in lines:
        raw = line.strip()
        if not raw:
            continue
        try:
            entry = json.loads(raw)
        except json.JSONDecodeError:
            continue
        if not isinstance(entry, dict):
            continue
        ts_raw = entry.get("timestamp")
        if isinstance(ts_raw, str):
            try:
                ts = datetime.fromisoformat(ts_raw.replace("Z", "+00:00"))
                if ts.tzinfo is None:
                    ts = ts.replace(tzinfo=timezone.utc)
                if ts < cutoff:
                    continue
            except ValueError:
                pass

        summary["total_calls"] += 1
        if entry.get("status") == "ok":
            summary["ok_calls"] += 1
        else:
            summary["fail_calls"] += 1
        in_tok = int(entry.get("est_in_tokens") or 0)
        out_tok = int(entry.get("est_out_tokens") or 0)
        summary["est_in_tokens"] += in_tok
        summary["est_out_tokens"] += out_tok
        summary["retries"] += int(entry.get("retries") or 0)
        if entry.get("truncated"):
            summary["truncated"] += 1
        if entry.get("quota_alert"):
            summary["quota_alerts"] += 1

        provider = str(entry.get("provider") or "unknown")
        prov_bucket = summary["by_provider"].setdefault(
            provider, {"calls": 0, "est_in_tokens": 0, "est_out_tokens": 0}
        )
        prov_bucket["calls"] += 1
        prov_bucket["est_in_tokens"] += in_tok
        prov_bucket["est_out_tokens"] += out_tok

        category = str(entry.get("category") or "unknown")
        cat_bucket = summary["by_category"].setdefault(
            category, {"calls": 0, "est_in_tokens": 0, "est_out_tokens": 0}
        )
        cat_bucket["calls"] += 1
        cat_bucket["est_in_tokens"] += in_tok
        cat_bucket["est_out_tokens"] += out_tok

        quota_pct = entry.get("quota_remaining_pct")
        if isinstance(quota_pct, (int, float)):
            q_val = float(quota_pct)
            summary["latest_quota_by_provider"][provider] = q_val
            lowest = summary["lowest_quota_remaining_pct"]
            if lowest is None or q_val < lowest:
                summary["lowest_quota_remaining_pct"] = q_val
                summary["quota_remaining_pct"] = q_val
            if q_val <= QUOTA_ALERT_THRESHOLD_PCT:
                summary["quota_alert_active"] = True
                summary["quota_alert"] = True

    return summary
