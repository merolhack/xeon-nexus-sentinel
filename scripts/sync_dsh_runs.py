#!/usr/bin/env python3
"""Sync non-sensitive dsh orchestrator report summaries to Cloud Relay (/api/agents/runs).

Pure Python 3.8+ stdlib. Never uploads prompts, logs, or secrets.
"""

import argparse
import json
import os
from pathlib import Path
import sys
from typing import Any, Dict, List, Optional
import urllib.error
import urllib.request

DEFAULT_REPORT_DIR = Path.home() / ".dsh" / "orchestrator-reports"


def collect_runs(report_dir: Path, limit: int = 50) -> List[Dict[str, Any]]:
    if not report_dir.exists():
        return []
    rows: List[Dict[str, Any]] = []
    for fp in sorted(report_dir.glob("*.jsonl"), reverse=True):
        try:
            lines = fp.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        for idx, line in enumerate(lines):
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            task_id = str(rec.get("task") or f"t{idx + 1}")[:64]
            run_id = f"{fp.stem}-{task_id}"[:96]
            changed = rec.get("changed")
            changed_files = [str(f)[:160] for f in changed[:50]] if isinstance(changed, list) else []
            ts_raw = str(rec.get("ts") or "")[:40]
            if ts_raw and "+" not in ts_raw and not ts_raw.endswith("Z"):
                ts_raw = ts_raw + "Z"
            rows.append(
                {
                    "run_id": run_id,
                    "source": "dsh-orchestrator",
                    "repo": str(rec.get("repo") or "unknown")[:128],
                    "task_id": task_id,
                    "status": str(rec.get("status") or "unknown")[:32],
                    "elapsed_s": float(rec["elapsed_s"]) if rec.get("elapsed_s") is not None else None,
                    "changed_files": changed_files,
                    "model": str(rec["model"])[:96] if rec.get("model") else None,
                    "started_at": ts_raw or None,
                }
            )
            if len(rows) >= limit:
                return rows
    return rows


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Sync dsh orchestrator-reports summaries to Cloud Relay.")
    parser.add_argument("--report-dir", default=str(DEFAULT_REPORT_DIR))
    parser.add_argument("--relay-url", default=os.environ.get("CLOUD_RELAY_URL", ""))
    parser.add_argument("--token", default=os.environ.get("METRICS_API_TOKEN", ""))
    parser.add_argument("--limit", type=int, default=50)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--timeout", type=float, default=10.0)
    args = parser.parse_args(argv)

    runs = collect_runs(Path(args.report_dir).expanduser(), limit=max(1, min(args.limit, 100)))
    if args.dry_run:
        print(json.dumps({"count": len(runs), "runs": runs}, indent=2))
        return 0
    if not args.relay_url or not args.token:
        print("[ERROR] Set --relay-url / CLOUD_RELAY_URL and --token / METRICS_API_TOKEN.", file=sys.stderr)
        return 2
    if not runs:
        print("[INFO] No agent runs found.")
        return 0

    req = urllib.request.Request(
        args.relay_url.rstrip("/") + "/api/agents/runs",
        data=json.dumps({"runs": runs}).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {args.token}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=args.timeout) as resp:
            print(f"[OK] Synced {len(runs)} agent runs (HTTP {resp.status}).")
            return 0
    except (urllib.error.URLError, TimeoutError) as exc:
        print(f"[ERROR] Failed syncing agent runs: {type(exc).__name__}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
