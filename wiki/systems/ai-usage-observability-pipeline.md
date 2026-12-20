---
type: system
title: "Pipeline de Observabilidad IA (LiteLLM → Render → Supabase → Next.js)"
description: "Implementación P1: colector incremental scripts/ai_usage_collector.py, tabla llm_usage_hourly (RLS service_role), endpoints /api/ai/usage y /api/ai/summary en Cloud Relay y panel AiUsagePanel.tsx en Next.js."
tags: [observability, litellm, supabase, render, nextjs, telemetry, p1, zero-secrets]
created: 2026-12-19
updated: 2026-12-19
status: active
---

# Pipeline de Observabilidad IA (Fase P1)

Conecta los registros JSONL reales del proxy **LiteLLM** (`llm_calls.jsonl` en Windows/WSL) con **Render**, **Supabase Postgres** y el dashboard **Next.js** sin exponer prompts, respuestas ni credenciales.

> Relacionado:
> - Arquitectura objetivo en 3 planos: [unified-remote-ai-agent-stack.md](../concepts/unified-remote-ai-agent-stack.md)
> - Banco LiteLLM y `custom_callbacks.py`: [agent-orchestration-bench.md](agent-orchestration-bench.md)
> - Cloud Relay API: [cloud-relay-api.md](cloud-relay-api.md)

---

## 1. Componentes implementados

| Capa | Archivo | Función |
| :--- | :--- | :--- |
| **Migración Supabase** | `supabase/migrations/20261219173500_add_llm_usage_hourly.sql` | Tabla `public.llm_usage_hourly` (`PK (hour_bucket, alias)`), RLS habilitado, solo `service_role`. |
| **Cloud Relay store** | `cloud-relay/app/store.py` | `AiUsageStore` en memoria acotado (`MAX_BUCKETS = 400`) para operar incluso sin Supabase. |
| **Cliente Supabase** | `cloud-relay/app/supabase_client.py` | `sync_llm_usage()` (upsert idempotente) y `get_llm_usage_history(hours, alias)`. |
| **API Relay** | `cloud-relay/app/main.py` | `POST /api/ai/usage` (Bearer `METRICS_API_TOKEN`, `hmac.compare_digest`) y `GET /api/ai/summary` (JWT, `Cache-Control: private, max-age=30`). |
| **Colector stdlib** | `scripts/ai_usage_collector.py` | Lee `llm_calls.jsonl` (Python 3.8+ stdlib), agrupa por `(hour_bucket, alias)` con `P50`/`P95` y `count_429`, envía en lotes ≤ 100 (`timeout=10 s`). |
| **Dashboard Next.js** | `dashboard/src/lib/api.ts` + `dashboard/src/components/AiUsagePanel.tsx` | Tarjetas de peticiones, Prompt Cache Hit %, HTTP `429`, tokens de salida y tabla por alias. |

---

## 2. Validación en vivo (`--dry-run` sobre `llm_calls.jsonl`)

Ejecución real: `python3 scripts/ai_usage_collector.py --hours 720 --dry-run`

- **Log detectado:** `/mnt/c/Users/lenin/Documents/AIDevelopment/ollama/qwen3-8b-8k/logs/llm_calls.jsonl`
- **Cubetas horarias extraídas:** `70`
- **Hallazgo operativo real (2026-12-19 02:00–04:00 UTC):**
  - `nemotron-lightning-nvidia`: `98` OK (`0` errores, `~58%` cache hit, `P50 ~5.6–5.9 s`, `P95 ~13.6 s`).
  - `cohere-command-a-plus`: `30` OK (`0` errores, `~30.7%` cache hit, `P50 4.29 s`, `P95 8.60 s`).
  - **`kimi-k3-pro-nvidia`:** `8` fallos de `8` peticiones (`0` OK, `0` HTTP 429) con latencia **`~6,000,160 ms`** (~100 min), evidenciando timeouts excesivos en el cliente/proveedor cuando ese modelo queda colgado.

---

## 3. Uso operativo

```bash
# Vista previa local sin enviar datos
python3 scripts/ai_usage_collector.py --hours 48 --dry-run

# Envío hacia Cloud Relay (requiere CLOUD_RELAY_URL y METRICS_API_TOKEN)
CLOUD_RELAY_URL=https://xeon-nexus-cloud-relay.onrender.com \
METRICS_API_TOKEN="$METRICS_API_TOKEN" \
python3 scripts/ai_usage_collector.py --hours 48
```

### Estado desplegado en producción (2026-12-19)
- **Supabase (`rjnjdkkwsoxhgievxnjn`):** migración aplicada (`20261219174808_add_llm_usage_hourly`), Security Advisor `0 WARN / 0 ERROR` (5 avisos `INFO` esperados por RLS `service_role` only).
- **Render Cloud Relay:** desplegado vía commit `c8fb393` (`GET /api/ai/summary` responde `401` sin JWT).
- **GitHub Pages + CI:** `deploy.yml` (`50519223235`, `1m2s` `success`) y `ollama-agent-ci.yml` (`50519223209`, `12s` `success`).
- **Carga inicial verificada en `public.llm_usage_hourly`:** `70` cubetas, **`3,554` peticiones**, **`28` HTTP `429`** (`2026-12-09 23:00Z` → `2026-12-19 04:00Z`):

| Alias | Reqs | OK / Err | `429` | Prompt / Cached tokens |
| :--- | ---: | :---: | ---: | :--- |
| `nemotron-lightning-nvidia` | `3,396` | `3,362 / 34` | `28` | `127.68M` / `80.20M` (`62.8%`) |
| `cohere-command-a-plus` | `86` | `71 / 15` | `0` | `3.70M` / `1.40M` (`37.7%`) |
| `qwen3-agent-no-think` | `45` | `43 / 2` | `0` | `188.8k` / `0` |
| `unknown` | `16` | `0 / 16` | `0` | `0` / `0` |
| `kimi-k3-pro-nvidia` | `9` | `1 / 8` | `0` | `89` / `0` |
| `nemotron-super-vl-nvidia` | `1` | `1 / 0` | `0` | `19` / `0` |
| `groq-gpt-oss-120b` | `1` | `1 / 0` | `0` | `74` / `0` |

### Operación continua local (activo desde 2026-12-19)
- **Wrapper sin secretos:** `scripts/run_ai_sync.sh` (lee `METRICS_API_TOKEN` y origen de `METRICS_API_URL` desde `passive-income/.env` vía Python sin `eval`, `flock -n` anti-solapamiento, rotación `2 MiB`, `timeout 30s` por colector).
- **Crontab WSL (`cron.service` activo):** `*/5 * * * * /home/merolhack/fl/xeon-nexus-sentinel/scripts/run_ai_sync.sh`.
- **Log local:** `~/.local/state/xeon-nexus/ai_sync.log` (primera ejecución: `21` cubetas en ventana `48h` + `1` run `dsh`, `HTTP 200`).
- *Nota:* `.github/workflows/` no incluye auto-migración de Supabase; las migraciones `supabase/migrations/` se aplican vía Supabase MCP.
