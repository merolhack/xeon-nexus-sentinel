---
type: system
title: "Scripts Locales, Automatización Headless y Perfiles en ~/.dsh/"
description: "Auditoría técnica de ~/.dsh/scripts/start-dsh-clean.sh, orchestrate-feature.py, migrate_dsh_llm_pi_ai.py, perfiles Cordis y discrepancias detectadas respecto a los runbooks."
tags: [dsh, deepseek-harness, scripts, automation, start-dsh-clean, headless, orchestrator, wsl2]
created: 2026-12-19
updated: 2026-12-19
status: active
---

# Scripts Locales, Automatización Headless y Perfiles en `~/.dsh/`

Inventario y análisis operativo de la configuración global de **DeepSeek Harness** bajo `/home/merolhack/.dsh/`, con foco en `start-dsh-clean.sh` y la tubería de orquestación desatendida `orchestrate-feature.py`.

> Documentación relacionada:
> - DeepSeek Harness (`0.3.0-rc.4`): [deepseek-harness-dsh.md](deepseek-harness-dsh.md)
> - Plugin `@aiwayds/dsh-orchestrator`: [dsh-orchestrator-plugin.md](dsh-orchestrator-plugin.md)
> - Proyecto paralelo `agent-orchestration-bench`: [agent-orchestration-bench.md](agent-orchestration-bench.md)
> - Integración remota con Next.js: [unified-remote-ai-agent-stack.md](../concepts/unified-remote-ai-agent-stack.md)

---

## 1. Estructura relevante de `/home/merolhack/.dsh/`

| Ruta | Permisos / Tipo | Función |
| :--- | :--- | :--- |
| `.credentials.yaml` | `600` (archivo) | Credenciales locales de `dsh` (**no leer ni versionar**). |
| `cordis.patch.yml` | `600` (archivo) | Parche global (`home`): fija `sandbox-policy` (`mode: workspace-write`, `workspaceRoot: /home/merolhack/fl/dqro.mx`). |
| `orchestrator-config.yaml` | `600` (archivo) | Config del orquestador Python headless (`planner_model: qwen3-agent-no-think`, `max_tasks: 5`, `max_tool_calls: 15`, timeouts `900s`/`600s`). |
| `prompts/planner.md` | Texto | Prompt estricto de planificación JSON (reglas deterministas para `verify_cmd`, sin `|| echo`/`|| true`). |
| `prompts/task.md` | Texto | Plantilla por tarea atómica (allowlist de archivos, uso prioritario de `cbm_*`, límite de tool calls, cero secretos/LaTeX). |
| `scripts/start-dsh-clean.sh` | Shell (`bash`) | Wrapper de arranque limpio para `dsh web` con guardas sobre puerto `9749` y LiteLLM `:4000`. |
| `scripts/orchestrate-feature.py` | Python 3 | Orquestador headless: `brief` → plan JSON (LiteLLM) → ejecución por tarea (`dsh headless`) → `verify_cmd` → commit local. |
| `scripts/migrate_dsh_llm_pi_ai.py` | Python 3 | Script utilitario para sincronizar el bloque `llm-pi-ai` (6 modelos) entre perfiles, generando respaldo `.bak3`. |
| `orchestrator-reports/` | Directorio | Bitácora JSONL + logs de ejecuciones headless (ejemplo verificado: `20261218-081231.jsonl`, `t1` `ok`, `220.5 s`, archivo `README.md`). |
| `profiles/{headless,web,web-0.3-test}/` | Directorios | Perfiles aislados con su propio `cordis.patch.yml` y `package.json`. |
| `sessions/` y `sessions.bak/` | Directorios (`700`) | Historial de sesiones y respaldo previo a `0.3.0-rc.4`. |

---

## 2. Análisis detallado de `~/.dsh/scripts/start-dsh-clean.sh`

El script ejecuta 4 pasos secuenciales con `set -euo pipefail`:

1. **Liberación del puerto `9749` (Codebase Memory UI):**
   Si `lsof -i :9749` detecta un proceso escuchando, ejecuta `kill $(lsof -t -i :9749)` y espera `1 s`. Evita colisiones cuando el servidor UI HTTP de `codebase-memory-mcp` queda huérfano.
2. **Health check de LiteLLM (5 reintentos × `2 s`):**
   Consulta **`http://127.0.0.1:4000/health/liveliness`** buscando HTTP `200`. Si no responde `200`, imprime `[ERROR] LiteLLM no responde 200 en /health/liveliness. Arranca LiteLLM-Proxy en Windows.` y aborta (`exit 1`).
3. **Advertencia de repositorio sucio (no bloqueante):**
   Revisa `git -C /home/merolhack/fl/agent-orchestration-bench status --short`. Si hay cambios sin commitear, emite `[WARN]` porque el watcher de Codebase Memory puede reindexar en bucle.
4. **Lanzamiento final:**
   Ejecuta `exec dsh web "$@"` (hereda los argumentos adicionales del usuario, por ejemplo `--no-open` o `--port`).

### Estado tras endurecimiento P0 (2026-12-19)

Todas las discrepancias anteriores quedaron resueltas en `~/.dsh/scripts/start-dsh-clean.sh` (respaldo en `start-dsh-clean.sh.bak`) y versionadas en `scripts/start-dsh-clean.sh` (`bash -n` OK):

- **Perfil configurable:** `DSH_PROFILE="${DSH_PROFILE:-web}"` (ej. `DSH_PROFILE=web-0.3-test ~/.dsh/scripts/start-dsh-clean.sh --no-open`; respeta `--profile` explícito si se pasa por CLI).
- **Anti-hang:** `curl --max-time "${CURL_TIMEOUT:-5}"` contra `LITELLM_URL` (`http://127.0.0.1:4000/health/liveliness`).
- **Limpieza NTFS:** `CLEAN_ZONES="${CLEAN_ZONES:-1}"` invoca `scripts/clean_ntfs_zones.py` si existe en `CHECK_REPO`, o `find` acotado excluyendo `.git` y `node_modules`.
- **Repo configurable:** `CHECK_REPO="${CHECK_REPO:-/home/merolhack/fl/agent-orchestration-bench}"`.
- **Pendiente deliberado (sin alterar flujo `dqro.mx`):** el `sandbox-policy` global en `~/.dsh/cordis.patch.yml` y la reincorporación opcional de `dsh-codebase-memory-mcp` en `web-0.3-test` quedan documentados para cambio explícito del usuario.

---

## 3. Orquestador headless (`orchestrate-feature.py`)

Pipeline automatizado reusable para ejecución remota desatendida (sin abrir UI web):

```text
[Brief + repo]
     │
     ▼
1. call_llm() -> LiteLLM (:4000/v1/chat/completions)
   Modelo planner: qwen3-agent-no-think (orchestrator-config.yaml)
   Plantilla: prompts/planner.md -> JSON estricto (máx. 5 tareas)
     │
     ▼
2. Por cada tarea atómica:
   - Renderiza prompts/task.md (archivos allowlisted, máx. 15 tool calls, cbm_* primero)
   - Ejecuta dsh headless (timeout 900 s)
   - Valida allowed_path() contra git_status_paths()
   - Limpia *:Zone.Identifier
   - Corre verify_cmd determinista (timeout 600 s; prohibido || echo / || true)
     │
     ▼
3. Registro estructurado en ~/.dsh/orchestrator-reports/<timestamp>.jsonl
   + log completo por tarea en logs/<timestamp>-<id>.log
```

**Observación de seguridad y robustez:** `orchestrator-reports/*.jsonl` es una fuente ideal para exponer el estado de tareas de agentes de forma segura hacia el dashboard Next.js (metadatos: `ts`, `task`, `status`, `elapsed_s`, `changed`, sin necesidad de transmitir `.env` ni prompts sensibles).

---

## 4. Comparativa consolidada de perfiles (`~/.dsh/profiles/`)

| Perfil | Modelo por defecto (`agent-default-model`) | Catálogo `llm-pi-ai` | Plugins / Bundles extra |
| :--- | :--- | :--- | :--- |
| `headless` | Heredado / CLI | 6 alias (`qwen3` `8192`, 3 NIM, `groq`, `cohere` `436K`) | Base mínima para `orchestrate-feature.py` |
| `web` | `litellm` → `nemotron-lightning-nvidia` | 6 alias (`qwen3` `8192`, 3 NIM, `groq`, `cohere` `436K`) | `@lovedolove/dsh-codebase-memory-mcp`, `dsh-at-file`, `dsh-browser`, `dsh-hud` |
| `web-0.3-test` | `dsh-orchestrator` → `orchestrator` | 6 alias (`qwen3` `8192`, 3 NIM, `groq`, `cohere` `436K`, `timeoutMs: 1200000`) | `@aiwayds/dsh-orchestrator@1.8.1` |

*Nota:* `migrate_dsh_llm_pi_ai.py` explica por qué los 3 perfiles mantienen alineado `qwen3-agent-no-think` en `8192` tokens y `cohere-command-a-plus` en `436,000`.
