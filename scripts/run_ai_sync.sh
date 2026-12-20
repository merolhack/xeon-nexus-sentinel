#!/usr/bin/env bash
set -euo pipefail

# Periodic zero-secrets sync wrapper for Xeon-Nexus-Sentinel (cron every 5 min).
# Reads METRICS_API_TOKEN and METRICS_API_URL from passive-income/.env without logging values.

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ENV_FILE="${ENV_FILE:-$REPO_ROOT/passive-income/.env}"
STATE_DIR="${STATE_DIR:-$HOME/.local/state/xeon-nexus}"
LOCK_FILE="$STATE_DIR/ai_sync.lock"
LOG_FILE="$STATE_DIR/ai_sync.log"
MAX_LOG_BYTES=2097152

mkdir -p "$STATE_DIR"

# Rotate log if larger than 2 MiB
if [ -f "$LOG_FILE" ] && [ "$(wc -c < "$LOG_FILE")" -gt "$MAX_LOG_BYTES" ]; then
  mv -f "$LOG_FILE" "$LOG_FILE.1"
fi

# Prevent overlapping cron runs
if command -v flock >/dev/null 2>&1; then
  exec 9>"$LOCK_FILE"
  if ! flock -n 9; then
    exit 0
  fi
fi

if [ ! -f "$ENV_FILE" ]; then
  printf '[%s] [ERROR] Missing env file: %s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$ENV_FILE" >> "$LOG_FILE"
  exit 1
fi

# Safely parse only the two needed keys via Python (no shell eval, no secret printing)
read_env_vars() {
  python3 - "$ENV_FILE" <<'PY'
import sys
from pathlib import Path
from urllib.parse import urlsplit

vals = {}
for line in Path(sys.argv[1]).read_text(encoding="utf-8", errors="replace").splitlines():
    s = line.strip()
    if not s or s.startswith("#") or "=" not in s:
        continue
    k, v = s.split("=", 1)
    vals[k.strip()] = v.strip().strip('"').strip("'")

token = vals.get("METRICS_API_TOKEN", "")
raw_url = vals.get("METRICS_API_URL", "")
relay = "https://xeon-nexus-cloud-relay.onrender.com"
if raw_url.startswith("http"):
    sp = urlsplit(raw_url)
    relay = f"{sp.scheme}://{sp.netloc}"
print(relay)
print(token)
PY
}

{
  mapfile -t CFG < <(read_env_vars)
  RELAY_URL="${CFG[0]:-https://xeon-nexus-cloud-relay.onrender.com}"
  TOKEN="${CFG[1]:-}"

  if [ -z "$TOKEN" ]; then
    printf '[%s] [ERROR] METRICS_API_TOKEN empty in %s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$ENV_FILE"
    exit 2
  fi

  export CLOUD_RELAY_URL="$RELAY_URL"
  export METRICS_API_TOKEN="$TOKEN"

  printf '[%s] [SYNC] Starting ai_usage_collector + sync_dsh_runs -> %s\n' "$(date -u +%Y-%m-%dT%H:%M:%SZ)" "$CLOUD_RELAY_URL"
  timeout 30s python3 "$REPO_ROOT/scripts/ai_usage_collector.py" --hours 48 --timeout 15 || true
  timeout 30s python3 "$REPO_ROOT/scripts/sync_dsh_runs.py" --timeout 15 || true
} >> "$LOG_FILE" 2>&1
