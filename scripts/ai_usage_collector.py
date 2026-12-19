#!/usr/bin/env python3
"""Aggregate LiteLLM llm_calls.jsonl into hourly buckets and push to Cloud Relay.

Pure Python 3.8+ stdlib. Never transmits prompts, completions, API keys, or raw error text.
Supports incremental execution (default state file tracks no raw content, only aggregate
watermark) and safe --dry-run mode.
"""

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sys
from typing import Any, Dict, List, Optional, Tuple
import urllib.error
import urllib.request


DEFAULT_LOG_PATHS = (
    "/mnt/c/Users/lenin/Documents/AIDevelopment/ollama/qwen3-8b-8k/logs/llm_calls.jsonl",
    "/home/merolhack/fl/agent-orchestration-bench/logs/llm_calls.jsonl",
)


def _percentile(values: List[int], pct: float) -> int:
    if not values:
        return 0
    ordered = sorted(values)
    idx = int(round((pct / 100.0) * (len(ordered) - 1)))
    idx = max(0, min(idx, len(ordered) - 1))
    return ordered[idx]


def _resolve_log_path(explicit: Optional[str]) -> Path:
    if explicit:
        return Path(explicit).expanduser()
    env_val = os.environ.get("BENCH_CALLS_LOG") or os.environ.get("BENCH_LOG_PATH")
    if env_val:
        return Path(env_val).expanduser()
    for candidate in DEFAULT_LOG_PATHS:
        p = Path(candidate)
        if p.exists():
            return p
    return Path(DEFAULT_LOG_PATHS[0])


def aggregate_jsonl(log_path: Path, since_ts: float = 0.0) -> Tuple[List[Dict[str, Any]], float]:
    buckets: Dict[Tuple[str, str], Dict[str, Any]] = {}
    max_ts = since_ts
    if not log_path.exists():
        return [], max_ts

    with log_path.open("r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            ts_raw = rec.get("ts")
            try:
                ts_val = float(ts_raw)
            except (TypeError, ValueError):
                continue
            if ts_val < since_ts:
                continue
            if ts_val > max_ts:
                max_ts = ts_val

            dt = datetime.fromtimestamp(ts_val, tz=timezone.utc)
            hour_bucket = dt.replace(minute=0, second=0, microsecond=0).isoformat()
            alias = str(rec.get("alias") or rec.get("model") or "unknown").strip()[:96]
            if not alias:
                alias = "unknown"

            key = (hour_bucket, alias)
            acc = buckets.setdefault(
                key,
                {
                    "requests": 0,
                    "ok_count": 0,
                    "error_count": 0,
                    "count_429": 0,
                    "prompt_tokens": 0,
                    "cached_tokens": 0,
                    "completion_tokens": 0,
                    "latencies_ms": [],
                },
            )
            acc["requests"] += 1
            status_val = str(rec.get("status") or "").lower()
            http_status = rec.get("http_status")
            err_text = str(rec.get("error") or "")
            if status_val == "ok":
                acc["ok_count"] += 1
            else:
                acc["error_count"] += 1
                if http_status == 429 or "429" in err_text or "rate limit" in err_text.lower():
                    acc["count_429"] += 1

            acc["prompt_tokens"] += max(int(rec.get("prompt_tokens") or 0), 0)
            acc["cached_tokens"] += max(int(rec.get("cached_tokens") or 0), 0)
            acc["completion_tokens"] += max(int(rec.get("completion_tokens") or 0), 0)
            try:
                lat_ms = max(int(round(float(rec.get("latency_s") or 0.0) * 1000.0)), 0)
                acc["latencies_ms"].append(lat_ms)
            except (TypeError, ValueError):
                pass

    rows: List[Dict[str, Any]] = []
    for (hour_bucket, alias), acc in sorted(buckets.items()):
        lats = acc["latencies_ms"]
        rows.append(
            {
                "hour_bucket": hour_bucket,
                "alias": alias,
                "requests": acc["requests"],
                "ok_count": acc["ok_count"],
                "error_count": acc["error_count"],
                "count_429": acc["count_429"],
                "prompt_tokens": acc["prompt_tokens"],
                "cached_tokens": acc["cached_tokens"],
                "completion_tokens": acc["completion_tokens"],
                "p50_latency_ms": _percentile(lats, 50),
                "p95_latency_ms": _percentile(lats, 95),
            }
        )
    return rows, max_ts


def _post_buckets(relay_url: str, token: str, buckets: List[Dict[str, Any]], timeout: float = 10.0) -> int:
    url = relay_url.rstrip("/") + "/api/ai/usage"
    total_sent = 0
    for i in range(0, len(buckets), 100):
        chunk = buckets[i : i + 100]
        body = json.dumps({"buckets": chunk}).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=body,
            headers={
                "Authorization": f"Bearer {token}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if resp.status >= 400:
                raise RuntimeError(f"Cloud Relay HTTP {resp.status}")
        total_sent += len(chunk)
    return total_sent


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Aggregate LiteLLM JSONL metrics for Cloud Relay.")
    parser.add_argument("--log", default=None, help="Path to llm_calls.jsonl")
    parser.add_argument("--relay-url", default=os.environ.get("CLOUD_RELAY_URL", ""), help="Cloud Relay base URL")
    parser.add_argument("--token", default=os.environ.get("METRICS_API_TOKEN", ""), help="Bearer token")
    parser.add_argument("--hours", type=int, default=48, help="Window in hours to recompute cleanly (default 48)")
    parser.add_argument("--dry-run", action="store_true", help="Print aggregated summary without posting")
    parser.add_argument("--timeout", type=float, default=10.0, help="HTTP timeout in seconds")
    args = parser.parse_args(argv)

    log_path = _resolve_log_path(args.log)
    since_ts = max(0.0, datetime.now(timezone.utc).timestamp() - max(1, args.hours) * 3600)
    rows, _ = aggregate_jsonl(log_path, since_ts=since_ts)

    if args.dry_run:
        print(json.dumps({"log": str(log_path), "buckets_count": len(rows), "sample": rows[-5:]}, indent=2))
        return 0

    if not args.relay_url or not args.token:
        print("[ERROR] Set --relay-url / CLOUD_RELAY_URL and --token / METRICS_API_TOKEN.", file=sys.stderr)
        return 2

    if not rows:
        print("[INFO] No LLM usage buckets in window.")
        return 0

    try:
        sent = _post_buckets(args.relay_url, args.token, rows, timeout=args.timeout)
        print(f"[OK] Sent {sent} hourly LLM usage buckets to {args.relay_url}.")
        return 0
    except (urllib.error.URLError, TimeoutError, RuntimeError) as exc:
        print(f"[ERROR] Failed sending LLM usage buckets: {type(exc).__name__}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
