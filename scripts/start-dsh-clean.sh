#!/usr/bin/env bash
set -euo pipefail

# Hardened clean-start wrapper for DeepSeek Harness (dsh) in WSL2.
# Env overrides:
#   DSH_PROFILE   (default: web)               e.g. web-0.3-test
#   LITELLM_URL   (default: http://127.0.0.1:4000/health/liveliness)
#   CHECK_REPO    (default: /home/merolhack/fl/agent-orchestration-bench)
#   CLEAN_ZONES   (default: 1)                 1 = remove NTFS Zone.Identifier artifacts
#   CURL_TIMEOUT  (default: 5)                 strict anti-hang timeout in seconds

DSH_PROFILE="${DSH_PROFILE:-web}"
LITELLM_URL="${LITELLM_URL:-http://127.0.0.1:4000/health/liveliness}"
CHECK_REPO="${CHECK_REPO:-/home/merolhack/fl/agent-orchestration-bench}"
CLEAN_ZONES="${CLEAN_ZONES:-1}"
CURL_TIMEOUT="${CURL_TIMEOUT:-5}"

# 1. Free port 9749 if Codebase Memory UI server is still bound
if command -v lsof >/dev/null 2>&1 && lsof -i :9749 >/dev/null 2>&1; then
  kill $(lsof -t -i :9749) 2>/dev/null || true
  sleep 1
fi

# 2. Health check against LiteLLM /health/liveliness with strict timeout
ok=0
for i in $(seq 1 5); do
  code=$(curl -s --max-time "$CURL_TIMEOUT" -o /dev/null -w "%{http_code}" "$LITELLM_URL" || true)
  if [ "$code" = "200" ]; then
    ok=1
    break
  fi
  echo "Intentando $i/5: LiteLLM no saludable (code=$code), reintentando..."
  sleep 2
done

if [ "$ok" -ne 1 ]; then
  echo "[ERROR] LiteLLM no responde 200 en $LITELLM_URL. Arranca LiteLLM-Proxy en Windows." >&2
  exit 1
fi

# 3. Optional NTFS Zone.Identifier cleanup in CHECK_REPO
if [ "$CLEAN_ZONES" = "1" ] && [ -d "$CHECK_REPO" ]; then
  if [ -f "$CHECK_REPO/scripts/clean_ntfs_zones.py" ]; then
    python3 "$CHECK_REPO/scripts/clean_ntfs_zones.py" >/dev/null 2>&1 || true
  else
    find "$CHECK_REPO" \
      -path "$CHECK_REPO/.git" -prune -o \
      -path "$CHECK_REPO/node_modules" -prune -o \
      -name '*:Zone.Identifier' -type f -delete 2>/dev/null || true
  fi
fi

# 4. Warn if target repo has uncommitted changes (Codebase Memory watcher loop risk)
if [ -d "$CHECK_REPO/.git" ] && [ -n "$(git -C "$CHECK_REPO" status --short 2>/dev/null || true)" ]; then
  echo "[WARN] Repo $CHECK_REPO con cambios sucios; el watcher de Codebase Memory puede reindexar en bucle."
fi

# 5. Launch dsh with explicit profile unless caller already supplied --profile
for arg in "$@"; do
  if [ "$arg" = "--profile" ]; then
    exec dsh "$@"
  fi
done

exec dsh --profile "$DSH_PROFILE" "$@"
