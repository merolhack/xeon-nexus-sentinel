---
type: system
title: "ollama-agent: Modo LiteLLM Unificado y Bridge Codebase Memory Read-Only"
description: "Implementación P2 en ollama-agent: prefijo litellm:<alias> sobre 127.0.0.1:4000/v1 (fail-closed a Ollama para secretos) y endpoints read-only /api/cbm/* envolviendo codebase-memory-mcp cli."
tags: [ollama-agent, litellm, codebase-memory, tailscale, security, p2, fastapi]
created: 2026-12-19
updated: 2026-12-19
status: active
---

# `ollama-agent`: Modo LiteLLM y Bridge Codebase Memory (Fase P2)

Extiende el agente privado publicado por **Tailscale Serve** (`ollama-agent`) para consumir **LiteLLM** como backend unificado (`Ollama` + `NVIDIA NIM` + `Groq` + `Cohere`) y exponer consultas de **solo lectura** del grafo semántico **Codebase Memory** sin abrir el puerto `9749` ni aceptar rutas UNC.

> Relacionado:
> - Arquitectura objetivo en 3 planos: [unified-remote-ai-agent-stack.md](../concepts/unified-remote-ai-agent-stack.md)
> - Banco paralelo LiteLLM + CBM: [agent-orchestration-bench.md](agent-orchestration-bench.md)
> - Observabilidad IA (P1): [ai-usage-observability-pipeline.md](ai-usage-observability-pipeline.md)

---

## 1. Modo LiteLLM (`litellm:<alias>`)

| Variable de entorno | Validación | Comportamiento |
| :--- | :--- | :--- |
| `LITELLM_BASE_URL` | Opcional; si se define debe ser HTTP loopback (`127.0.0.1` / `localhost` / `::1`) con puerto explícito | Habilita el bloque `providers.litellm` en `GET /api/models` (`orchestration.litellm_enabled: true`). |
| `LITELLM_MASTER_KEY` | Solo entorno (nunca en código/VCS) | Enviada como `Authorization: Bearer` hacia LiteLLM `/v1/chat/completions`. |
| `LITELLM_ALLOWED_MODELS` | CSV opcional | Default: los 6 alias (`qwen3-agent-no-think`, `nemotron-lightning-nvidia`, `nemotron-super-vl-nvidia`, `kimi-k3-pro-nvidia`, `groq-gpt-oss-120b`, `cohere-command-a-plus`). |

- **Fail-closed intacto:** si `contains_sensitive_material()` detecta secretos o `task_category == "secretos_offline"`, `plan_execution_candidates()` continúa forzando exclusivamente **Ollama local** sin pasar por LiteLLM ni APIs en la nube.
- **Fallback controlado:** cualquier ruta `litellm:<alias>` mantiene respaldo hacia Ollama local si LiteLLM falla o excede timeout.
- **100% retrocompatible:** cuando `LITELLM_BASE_URL` no está definida, el comportamiento previo (`Ollama`/`NVIDIA`/`Groq` directo) no cambia.

---

## 2. Bridge Codebase Memory read-only (`ollama-agent/app/cbm.py`)

Todos los endpoints exigen el token de nodo (`require_agent_token`) y ejecutan `codebase-memory-mcp cli <tool> <json>` mediante `asyncio.create_subprocess_exec` (sin `shell=True`, timeout estricto de `10 s` con `kill()` si expira).

| Endpoint | Herramienta CBM | Validación / Límite |
| :--- | :--- | :--- |
| `GET /api/cbm/projects` | `list_projects` | Lista proyectos indexados (rutas POSIX). |
| `GET /api/cbm/status?project=<nombre>` | `index_status` | Regex `^[A-Za-z0-9._-]{1,160}$`, rechaza `..`, `/`, `\`. |
| `GET /api/cbm/architecture?project=<nombre>` | `get_architecture` | Igual validación de proyecto. |
| `POST /api/cbm/search` | `search_graph` | `name_pattern` ≤ 128 chars sin NUL/saltos; `limit` `1–100`. |

**Operaciones excluidas por seguridad:** `delete_project`, `index_repository` no restringido y `query_graph` (Cypher arbitrario) permanecen deshabilitados en este bridge.

---

## 3. Launchers operativos y estado actual (2026-12-19)

- **`scripts/start-ollama-agent.ps1` (Windows):** validado con `-CheckOnly` (`Runtime deps: OK`, `Bind: http://127.0.0.1:8765`, `LITELLM_BASE_URL: http://127.0.0.1:4000/v1`, `DSH_ALLOWED_REPOS: xeon-nexus-sentinel,agent-orchestration-bench`).
- **`scripts/start-ollama-agent.sh` (WSL):** **activo en vivo** sobre `127.0.0.1:8765` (`.venv` actualizado a **Python `3.12.8`**; `/api/models` responde `HTTP 401` sin token). El respaldo previo `.venv.bak-py38/` quedó sin rastrear en Git (no commitear).

## 4. Integración en Next.js (`OllamaConsole.tsx` + `ollama.ts`) — Fase 1A

- `dashboard/src/lib/ollama.ts`: añadido `litellm_enabled?: boolean` y `providers.litellm?: string[]` en `OllamaOrchestrationInfo`, parseados desde `GET /api/models`.
- `dashboard/src/components/OllamaConsole.tsx`: añadido soporte `id.startsWith("litellm:")` en `modelLabel()` y nuevo `<optgroup label="LiteLLM Proxy (:4000) · Multi-proveedor">` en el selector de modelos.
- Compatible con pruebas locales contra `http://127.0.0.1:8765` (sin requerir Tailscale Serve).
