#!/usr/bin/env bash
set -euo pipefail

# WSL launcher for ollama-agent (loopback only, exposed privately via Tailscale Serve).
# Loads credentials from repository .env without printing secret values.

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ENV_FILE="${ENV_FILE:-$REPO_ROOT/.env}"
EXTRA_ENV_FILE="${EXTRA_ENV_FILE:-$HOME/.config/xeon-nexus/ollama-agent.env}"
AGENT_DIR="$REPO_ROOT/ollama-agent"
BIND_HOST="${BIND_HOST:-127.0.0.1}"
PORT="${PORT:-8765}"
CHECK_ONLY="${CHECK_ONLY:-0}"

if [ ! -f "$ENV_FILE" ]; then
  echo "[ERROR] Missing env file: $ENV_FILE" >&2
  exit 1
fi

load_env_file() {
  local target="$1"
  [ -f "$target" ] || return 0
  while IFS= read -r line || [ -n "$line" ]; do
    line="${line%$'\r'}"
    [[ -z "$line" || "$line" =~ ^[[:space:]]*# || "$line" != *=* ]] && continue
    raw_k="${line%%=*}"
    raw_v="${line#*=}"
    k="$(echo "${raw_k:-}" | tr -d '[:space:]')"
    [[ -z "$k" || "$k" == \#* ]] && continue
    v="${raw_v:-}"
    v="${v#\"}"; v="${v%\"}"
    v="${v#\'}"; v="${v%\'}"
    if [ -z "${!k+x}" ]; then
      export "$k=$v"
    fi
  done < "$target"
}

load_env_file "$ENV_FILE"
load_env_file "$EXTRA_ENV_FILE"

export LITELLM_BASE_URL="${LITELLM_BASE_URL:-http://127.0.0.1:4000/v1}"
export DSH_ALLOWED_REPOS="${DSH_ALLOWED_REPOS:-xeon-nexus-sentinel,agent-orchestration-bench}"

if ! command -v dsh >/dev/null 2>&1; then
  for dsh_bin_dir in "$HOME"/.nvm/versions/node/v24.*/bin "$HOME"/.nvm/versions/node/*/bin; do
    if [ -x "$dsh_bin_dir/dsh" ]; then
      export PATH="$dsh_bin_dir:$PATH"
      break
    fi
  done
fi

for req in OLLAMA_AGENT_TOKEN OLLAMA_ALLOWED_MODELS DASHBOARD_ORIGINS; do
  if [ -z "${!req:-}" ]; then
    echo "[ERROR] Required env var missing: $req" >&2
    exit 1
  fi
done

PY_BIN="${PY_BIN:-$AGENT_DIR/.venv/bin/python}"
if [ ! -x "$PY_BIN" ]; then
  PY_BIN="python3"
fi

echo "ollama-agent WSL config OK: bind=http://${BIND_HOST}:${PORT} LITELLM_BASE_URL=${LITELLM_BASE_URL} DSH_ALLOWED_REPOS=${DSH_ALLOWED_REPOS}"

if [ "$CHECK_ONLY" = "1" ]; then
  "$PY_BIN" -c "import fastapi, uvicorn, httpx; print('Runtime deps: OK')"
  exit 0
fi

cd "$AGENT_DIR"
exec "$PY_BIN" -m uvicorn app.main:create_app --factory --host "$BIND_HOST" --port "$PORT"
