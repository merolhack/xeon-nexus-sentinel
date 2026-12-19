# LiteLLM Multi-Provider Orchestration Runbook

**Type:** runbook  
**Status:** active  
**Last reviewed:** 2026-12-15

---

## Overview

This runbook documents the LiteLLM gateway configuration for dsh multi-provider routing.
LiteLLM runs as a gateway at `http://127.0.0.1:4000` and mediates requests to:
- Ollama (local qwen3-agent-no-think, think:false)
- NVIDIA NIM (nemotron-lightning-nvidia, nemotron-super-vl-nvidia, kimi-k3-pro-nvidia)
- Groq (groq-gpt-oss-120b)
- OpenRouter (optional, activated only if OPENROUTER_API_KEY is non-empty)

---

## Gateway Health Checks

| Endpoint | Expected | Notes |
|---|---|---|
| `GET /health/liveliness` | `200` | Must return 200; blocking if non-200 |
| `GET /v1/models` | `200` | Authenticated with `LITELLM_MASTER_KEY`; lists available models |

**Failure action:** Do not continue until `/health/liveliness` returns 200.

---

## Environment Variables

| Variable | Required? | Description |
|---|---|---|
| `LITELLM_MASTER_KEY` | Yes | Master key for LiteLLM proxy authentication |
| `NVIDIA_API_KEY` | Yes | Required for NIM models (nemotron-lightning-nvidia, nemotron-super-vl-nvidia, kimi-k3-pro-nvidia) |
| `GROQ_API_KEY` | Yes | Required for groq-gpt-oss-120b |
| `OPENROUTER_API_KEY` | No | If non-empty, enables OpenRouter-free layer (rpd: 50) |

**Zero secrets:** Only env names may be referenced; never print secret values in logs/commits/outputs.

---

## Model Configuration

| Model ID | Provider | baseURL | think:false | contextWindow |
|---|---|---|---|---|
| `qwen3-agent-no-think` | litellm (Ollama) | `http://127.0.0.1:4000/v1` | Yes | **8192** |
| `kimi-k3-pro-nvidia` | litellm (NIM) | `https://integrate.api.nvidia.com/v1` | N/A | 131072 |
| `nemotron-super-vl-nvidia` | litellm (NIM) | `https://integrate.api.nvidia.com/v1` | N/A | 131072 |
| `nemotron-lightning-nvidia` | litellm (NIM) | `https://integrate.api.nvidia.com/v1` | N/A | 131072 |
| `groq-gpt-oss-120b` | litellm (Groq) | N/A | N/A | 131072 |
| `openrouter-free*` | litellm (OpenRouter) | N/A | N/A | N/A *(if key present)* |

*\*OpenRouter-free: only added to litellm_config.yaml if `OPENROUTER_API_KEY` is non-empty in `.env`. Limits: rpd: 50 (free tier).*

---

## Rate Limits (limits.yaml)

| Alias | rpd | tpd | tpm | Notes |
|---|---|---|---|---|
| `qwen3-agent-no-think` | — | — | — | Local: limited by 8 GB VRAM |
| `groq-gpt-oss-120b` | 1000* | 200000 | 8000 | Free tier; avoid loop testing (429 risk) |
| `openrouter-free` | **50** | — | — | Only if OPENROUTER_API_KEY set |

*\*Possible adjustment to 100 since 2026-12-14 (unconfirmed).*

---

## Routing Logic

1. **dsh profile `web`** uses `agent-default-model` → `litellm` → `nemotron-lightning-nvidia`
2. **Bench runner** reads `BENCH_MODEL` from `.env` (default: `nemotron-lightning-nvidia`)
3. **OpenRouter insertion:** If `OPENROUTER_API_KEY` is non-empty in `.env`, the `openrouter-free` alias is uncommented in `litellm_config.yaml` and the LiteLLM proxy is restarted.
4. **If `OPENROUTER_API_KEY` is empty/absent:** OpenRouter config remains commented out; no change to proxy.

---

## Operational Steps

### 1. Verify Gateway Health

```bash
curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:4000/health/liveliness
# Must return 200
```

### 2. List Available Models

```bash
curl -s "http://127.0.0.1:4000/v1/models" -H "Authorization: Bearer $(grep '^LITELLM_MASTER_KEY=' ~/.env | cut -d= -f2)"
```

### 3. Update cordis.patch.yml (qwen3 contextWindow)

```yaml
- id: qwen3-agent-no-think
  name: Qwen3 8B local
  contextWindow: 8192  # was 16384
```

### 4. Restart LiteLLM Proxy (if OpenRouter config changed)

```bash
# Only if OPENROUTER_API_KEY was added/removed
# Kill and restart the proxy process
```

### 5. Validate dsh Config

```bash
dsh --profile web --dump-config | grep -A 40 'id: llm-pi-ai'
```

### 6. Update wiki/log.md

Append an entry documenting the change (see format below).

### 7. Commit locally (no git push)

```bash
git add wiki/index.md wiki/log.md cordis.patch.yml litellm_config.yaml .env.example limits.yaml
git commit -m "chore(dsh): align qwen contextWindow to 8192 and document LiteLLM multi-provider routing"
# Do NOT git push --force; no branch deletion
```

### 8. Reindex codebase-memory

```bash
# Required after any file changes in agent-orchestration-bench
```

### 9. Clean Zone.Identifier files

```bash
python3 scripts/clean_ntfs_zones.py
```

---

## wiki/index.md Entry

Add a one-line entry under the LLM section:

```markdown
* [LiteLLM multi-provider runbook](wiki/runbooks/dsh-litellm-multi-provider.md) — Routing config for Ollama, NIM, Groq, optional OpenRouter
```

## wiki/log.md Entry (append)

```markdown
### [2026-12-15] LiteLLM multi-provider orchestration alignment

- **Autor / Agente:** lead (root agent)
- **Objetivo:** Alinear qwen3 contextWindow a 8192, documentar enrutamiento multi-provider LiteLLM, actualizar config/cordis.patch.yml y runbook
- **Cambios realizados:**
  - `cordis.patch.yml`: contextWindow qwen3-agent-no-think 16384→8192
  - `wiki/runbooks/dsh-litellm-multi-provider.md`: nuevo runbook ≤150 líneas
  - `wiki/index.md`: agregada entrada al runbook
  - `wiki/log.md`: entrada de decisión añadida
  - Sin cambios en OpenRouter (KEY no configurada)
```

---

## Verification Checklist

- [ ] `/health/liveliness` returns 200
- [ ] `/v1/models` authenticated returns models list
- [ ] `contextWindow` for `qwen3-agent-no-think` is 8192 in cordis.patch.yml
- [ ] OpenRouter config: commented if KEY absent, uncommented if present
- [ ] `limits.yaml` openrouter-free rpd: 50
- [ ] Runbook created at `wiki/runbooks/dsh-litellm-multi-provider.md` ≤150 lines
- [ ] `wiki/index.md` updated with runbook entry
- [ ] `wiki/log.md` appended with decision entry
- [ ] `dsh --profile web --dump-config` valid
- [ ] Local commit on main (no push)
- [ ] codebase-memory reindexed
- [ ] Zone.Identifier cleaned