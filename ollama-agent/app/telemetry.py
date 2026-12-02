import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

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
    }
    try:
        log_path = get_telemetry_log_path()
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with log_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry, ensure_ascii=False) + "\n")
    except OSError:
        pass
