---
type: concept
title: "Troubleshooting y Particularidades de DSH, LiteLLM, Ollama, NIM, Groq y Cohere"
description: "Matriz consolidada de fallos conocidos, causas raíz, soluciones verificadas y reglas no aplicables destiladas de los documentos históricos del stack local y nube."
tags: [dsh, litellm, ollama, nvidia-nim, groq, cohere, codebase-memory, docker, wsl, troubleshooting]
created: 2026-12-20
updated: 2026-12-20
status: active
sources:
  - wiki/raw/dsh-litellm-ollama-lessons-learned.md
related:
  - wiki/systems/agent-orchestration-bench.md
  - wiki/systems/deepseek-harness-dsh.md
  - wiki/systems/dsh-local-scripts-and-automation.md
  - wiki/concepts/ollama-vram-cold-load-timeouts.md
---

# Troubleshooting y Particularidades del Stack IA Local/Nube

Referencia rápida de errores reales y soluciones vigentes para **Xeon-Nexus-Sentinel**, extraída del compendio histórico [dsh-litellm-ollama-lessons-learned.md](../raw/dsh-litellm-ollama-lessons-learned.md).

---

## 1. Matriz de errores y soluciones verificadas

| Componente | Síntoma / Error | Causa raíz | Solución vigente |
| :--- | :--- | :--- | :--- |
| **LiteLLM (Windows)** | `UnicodeEncodeError` en `cp1252` al arrancar | Banner sin consola en Task Scheduler | Fijar `PYTHONIOENCODING=utf-8` y `PYTHONUTF8=1` en `run-litellm-daemon.ps1`. |
| **LiteLLM (Windows)** | Health check inconsistente | `/health` simple no refleja disponibilidad real | Usar siempre `http://127.0.0.1:4000/health/liveliness` (debe devolver `200 "I'm alive!"`). |
| **LiteLLM (Windows)** | `num_ctx` ignorado en Ollama | `drop_params: true` descarta `extra_body.options.num_ctx` | Fijar `PARAMETER num_ctx 8192` en el `Modelfile` de Ollama (`~6.2 GB`, 100% GPU). |
| **LiteLLM (Windows)** | Puerto `:4000` ocupado tras reiniciar | `Stop-ScheduledTask` no mata hijos `python.exe`/`litellm.exe` | Revisar `netstat -ano | findstr :4000`, matar PID antiguo y verificar **un solo** PID escuchando. |
| **Groq** | HTTP `400` por `reasoning_content` | Uso del prefijo `openai/` para Groq | Usar siempre el adaptador nativo `groq/openai/gpt-oss-120b`; respetar cuello real de **8K TPM**. |
| **Cohere** | `INVALID_CONFIG` (`supportsStrictTools`) | Claves exclusivas de `anthropic-messages` | En `openai-completions` usar solo `compat: { maxTokensField: max_tokens }`. |
| **Cohere** | Etiquetas `<co>...</co: 4:[0]>` y *tool calls* alucinadas | `/compatibility/v1` no soporta tool-calling estricto | **No usar Cohere** como Planner/Executor para edición de archivos; usar NIM (`Nemotron Lightning`). |
| **NVIDIA NIM (Kimi K3 Pro)** | `pi-ai stream idle timeout after 300000ms` | TTFB de `60–120+ s` y buffering de `tool_calls` | Subir `streamIdleTimeoutMs: 1200000` o usar `nemotron-lightning-nvidia` como Executor. |
| **NVIDIA NIM (Nemotron)** | `content: None` en planner JSON | `max_tokens=1500` agotado en `reasoning_content` | Subir `max_tokens` a `8192` (o usar `qwen3-agent-no-think`) y proteger `strip_json` contra `None`. |
| **DSH `0.3.0-rc.4`** | `sets "DSH_ALLOWED_REPOS", which only the launching environment may set` | `dsh-app-boot` prohíbe variables `DSH_*` dentro del `.env` del CWD | Mover `DSH_ALLOWED_REPOS` fuera de `.env` a `~/.config/xeon-nexus/ollama-agent.env` (`chmod 600`), cargado por `scripts/start-ollama-agent.sh`. |
| **`dsh_runner.py`** | Job `POST /api/agents/jobs` falla en `0.04 s` con `returncode: 2` | Se pasaba `--max-tasks` (flag inexistente en `orchestrate-feature.py`) y faltaba `--auto-approve-plan` (`input()` bloquea/falla) | Pasar `max_tasks` vía `--config <tmp.yaml>` (eliminado en `finally`) y `--auto-approve-plan`. Validado en vivo (`202` → `running` → `DELETE` → `cancelled`, `rc=-15`). |
| **DSH `0.3.0-rc.4`** | `too many arguments: Expected 0, got 1: web` | Mezclar `--profile <custom>` con subcomando `web` | Perfil custom: `dsh --profile web-0.3-test` (**sin** `web`). Perfil default (`start-dsh-clean.sh`): `dsh web`. |
| **DSH `0.3.0-rc.4`** | `overridden by a home patch` / `NO_ADAPTER` | `llm-pi-ai` en `~/.dsh/cordis.patch.yml` (home) | Mantener `llm-pi-ai` en `profiles/<perfil>/cordis.patch.yml`; migrar con `migrate_dsh_llm_pi_ai.py`. |
| **DSH `0.3.0-rc.4`** | Fallo de carga por esquema antiguo | Clave eliminada `agents: []` en `cordis.patch.yml` | Borrar `agents: []` de los parches. |
| **DSH `0.3.0-rc.4`** | Bucle `summary is not smaller than the shadowed content` | Bloque `compaction` agresivo o historial fragmentado | Quitar bloque `compaction` manual y abrir **New Session**. |
| **DSH plugins** | `incompatible` / `ERR_MODULE_NOT_FOUND` (`patcher.mjs`) | Binario antiguo `~/.npm-global/bin/dsh` (Node 22) o plugins 0.2.x | Usar Node `>= 24.22.3` (`nvm use 24`), eliminar `~/.npm-global/bin/dsh`. No instalar `@lovedolove/dsh-codebase-memory-mcp@0.1.10`, `@yukari316/dsh-toolcall-compat@0.1.4` ni `dsh-llm-context-guard` en `0.3.0-rc.4`. |
| **DSH Orchestrator** | `Some fields are invalid` o diff corrupto oculto | Planner y Executor idénticos; contador `Tasks 0/5` poco fiable | Usar modelos distintos en `provider + model + effort` y **siempre** auditar `git show HEAD -- <archivo>`. |
| **Codebase Memory** | Bucle `watcher.changed` / `watcher.reindex` | `strategy=git` reindexa si `git status` está sucio | Dejar el repo limpio (`commit`/`stash`) antes de iniciar `dsh` o la UI `:9749`. |
| **Codebase Memory** | `ui.unavailable port=9749 reason=in_use` | Proceso previo `--ui=true` sigue vivo | Ejecutar `pkill -f "codebase-memory-mcp.*--ui=true"` o usar `start-dsh-clean.sh`. |
| **Docker + WSL2** | `ERROR_NETNAME_DELETED` | `wsl --shutdown` con Docker Desktop abierto | Cerrar Docker Desktop (Quit) antes de `wsl --shutdown`; desactivar Kubernetes si no se usa (`4–6 GB` RAM). |

---

## 2. Endpoints de imagen y video (verificación empírica)

- **Ollama Windows:** **no** genera imagen ni video (`x/flux2-klein` / `x/imagegen` retirados/MLX-only; `qwen3-vl` solo analiza imágenes).
- **Pollinations (`image.pollinations.ai`):** gratuito sin clave (`HTTP 200`, JPEG ~20 KB).
- **Hugging Face `hf-inference`:** retirado (`HTTP 410 deprecated`).
- **Gemini `gemini-3-pro-image`:** operativo pero **de pago**.
- **`gemini-omni-1.1-flash`:** `HTTP 400` en `:generateContent` (requiere Interactions API).

---

## 3. Reglas del documento histórico que **NO** aplican en `xeon-nexus-sentinel`

1. **`MAX_NON_OFFLINE_PROMPT_BYTES=8192` en `ollama-local`:** **no adoptado**. En este repositorio rige la directiva de `AGENTS.md`: `ollama-local` (`qwen3:8b-agent`, `fail-closed`) solo recibe prompts `≤ 1.5 KB` cuando llevan secretos o en modo offline.
2. **Limpieza `find ... -name '*:Zone.Identifier' -delete`:** reemplazada por el script estándar `python3 scripts/clean_ntfs_zones.py` (`npm run ops:clean-ntfs`).
3. **Rutas y archivos de otros repositorios** (`freelancemexico`, `dqro.mx`, `client_secret_*.json` en `Documents/Freelances/google_secrets/`): se conservan únicamente como contexto en [wiki/raw/dsh-litellm-ollama-lessons-learned.md](../raw/dsh-litellm-ollama-lessons-learned.md).
