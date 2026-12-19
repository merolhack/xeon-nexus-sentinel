---
type: concept
title: "Arquitectura Unificada: Administración Remota de Agentes IA desde Next.js"
description: "Mapa de integración en 3 planos para conectar el dashboard Next.js (GitHub Pages) con dsh, Codebase Memory, LiteLLM, Supabase, Render, NVIDIA NIM, Groq y Ollama sin exponer secretos ni puertos locales."
tags: [architecture, nextjs, dsh, codebase-memory, litellm, supabase, render, nvidia-nim, groq, ollama, tailscale, roadmap]
created: 2026-12-19
updated: 2026-12-19
status: active
---

# Arquitectura Unificada: Administración Remota de Agentes IA

Diseño modular para conectar el frontend estático **Next.js (`output: 'export'`, GitHub Pages)** con los 8 componentes del ecosistema: **`dsh`**, **`codebase-memory`**, **`LiteLLM`**, **`Supabase`**, **`Render`**, **`NVIDIA NIM`**, **`Groq`** y **`Ollama`** (+ **`Cohere`** ya configurado en LiteLLM).

> Documentación base:
> - Proyecto bench / LiteLLM / CBM: [agent-orchestration-bench.md](../systems/agent-orchestration-bench.md)
> - Scripts y orquestador headless `~/.dsh/`: [dsh-local-scripts-and-automation.md](../systems/dsh-local-scripts-and-automation.md)
> - Acceso remoto seguro de `dsh`: [dsh-remote-connection-and-security.md](dsh-remote-connection-and-security.md)
> - Telemetría actual e interoperabilidad: [telemetry-evolution-and-external-consumers.md](../synthesis/telemetry-evolution-and-external-consumers.md)
> - Publicación privada por Tailscale Serve: [remote-mcp-over-tailscale.md](../systems/remote-mcp-over-tailscale.md)

---

## 1. Matriz de estado real (al 2026-12-19)

| Componente | Estado en Next.js | Cómo se integra hoy | Qué falta conectar |
| :--- | :---: | :--- | :--- |
| **Render (`Cloud Relay`)** | ✅ Conectado | `dashboard/src/lib/api.ts` → `https://xeon-nexus-cloud-relay.onrender.com` (JWT, `/api/snapshot`, históricos) | Endpoints de agregados IA (`POST /api/ai/usage`, `GET /api/ai/summary`) y estado de jobs (`POST/GET /api/agents/runs`). |
| **Supabase (Postgres 17)** | ✅ Conectado (vía Render) | 3 tablas (`container_traffic_daily`, `server_telemetry_hourly`, `myst_node_daily`), RLS `service_role` only | Nuevas tablas de agregados: `llm_usage_hourly` (tokens, caché, `429`, latencia por alias) y `agent_runs` (resumen de `dsh`/`orchestrate-feature.py`). |
| **Ollama (`11434`)** | 🟡 Parcial | `OllamaConsole.tsx` → `ollama-agent` (Tailscale) → Ollama directo | Unificar tras **LiteLLM (`:4000`)** para evitar doble camino y asegurar `num_ctx 8192` + `think: false` en un solo sitio. |
| **NVIDIA NIM** | 🟡 Parcial | `ollama-agent` lo llama directo con su propia lógica de fallback | Enrutar vía **LiteLLM** (comparte ~40 RPM entre 3 alias; requiere lectura centralizada de `429`). |
| **Groq** | 🟡 Parcial | `ollama-agent` lo llama directo | Enrutar vía **LiteLLM** con adaptador nativo `groq/` y control del cuello **`8K TPM`**. |
| **LiteLLM (`:4000`, Windows)** | ❌ Desconectado de Next.js | Sirve a `dsh`, Aider, Vixl y bench; escribe `logs/llm_calls.jsonl` + OTel Jaeger `:16686` | Conectar **colector** (`llm_calls.jsonl` → Render → Supabase) y hacer que `ollama-agent` consuma `:4000/v1` como backend único. |
| **Codebase Memory (`0.9.0`)** | ❌ Desconectado de Next.js | MCP `stdio` local / UI `:9749` (usado por IDE y `dsh` perfil `web`) | Añadir endpoints de **solo lectura** en `ollama-agent` que envuelvan `codebase-memory-mcp cli` (`list_projects`, `index_status`, `get_architecture`, `search_graph`, `detect_changes`). |
| **`dsh` (`:3080` + headless)** | ❌ Desconectado de Next.js | Se arranca manualmente en WSL (`start-dsh-clean.sh` / `dsh --profile web-0.3-test`) | 1) Enlace privado por Tailscale Serve (`--public-url` + `--trusted-host`) para UI interactiva. 2) Cola allowlisted en `ollama-agent` para lanzar `orchestrate-feature.py` / `dsh headless` y leer `orchestrator-reports/*.jsonl`. |

---

## 2. Arquitectura objetivo en 3 planos (Zero Trust)

Al ser Next.js un export estático público (GitHub Pages), **jamás debe almacenar `LITELLM_MASTER_KEY`, `SUPABASE_SECRET_KEY`, `NVIDIA_API_KEY`, `GROQ_API_KEY` ni exponer `127.0.0.1` al Internet público**.

```text
┌────────────────────────────────────────────────────────────────────────────┐
│ PLANO 1: CONTROL & OBSERVABILIDAD (Público autenticado con JWT)           │
│                                                                            │
│   [Next.js Dashboard (GitHub Pages)]                                       │
│          │  HTTPS + JWT (24h)                                              │
│          ▼                                                                 │
│   [Render: Cloud Relay FastAPI]  ──(service_role)──▶  [Supabase Postgres]  │
│     • /api/snapshot (infra + passive)                 • traffic / myst     │
│     • /api/ai/summary  (NUEVO)                        • llm_usage_hourly   │
│     • /api/agents/runs (NUEVO)                        • agent_runs         │
└────────────────────────────────────────────────────────────────────────────┘
           ▲ (push periódico sin prompts ni secretos)
           │
┌────────────────────────────────────────────────────────────────────────────┐
│ PLANO 2: EJECUCIÓN PRIVADA (Solo Tailscale Serve / HTTPS interno)          │
│                                                                            │
│   [Next.js Dashboard en dispositivo con Tailscale]                         │
│          │  HTTPS privado (*.ts.net) + Token de nodo                       │
│          ▼                                                                 │
│   [ollama-agent / Agent Control Plane (WSL2)]                              │
│     • Proxy chat / diff  ──▶  LiteLLM (:4000)                              │
│     • Bridge CBM read-only ─▶ codebase-memory-mcp cli (rutas POSIX)        │
│     • Runner allowlisted  ──▶ orchestrate-feature.py / dsh headless        │
│     • Sync telemetría     ──▶ lee llm_calls.jsonl + orchestrator-reports/  │
│                                                                            │
│   [dsh Web UI (:3080)] publicada vía Tailscale Serve                       │
│     (--public-url https://<host>.ts.net --trusted-host <host>.ts.net)      │
└────────────────────────────────────────────────────────────────────────────┘
           │  127.0.0.1 (solo loopback local)
           ▼
┌────────────────────────────────────────────────────────────────────────────┐
│ PLANO 3: INFERENCIA UNIFICADA (Windows nativo + Cloud APIs)                │
│                                                                            │
│   [LiteLLM Proxy (:4000) + custom_callbacks.py + OTel -> Jaeger (:16686)]  │
│     ├─ Ollama local (:11434)  -> qwen3:8b-agent (num_ctx 8192, 100% GPU)   │
│     ├─ NVIDIA NIM             -> kimi-k3-pro, nemotron-vl, lightning (~40RPM)│
│     ├─ Groq (nativo groq/)    -> gpt-oss-120b (8K TPM cuello real)         │
│     └─ Cohere                 -> command-a-plus (436K ctx, planner)        │
└────────────────────────────────────────────────────────────────────────────┘
```

---

## 3. Contratos mínimos para conectar las piezas faltantes

### 3.1 `LiteLLM` → `Render` → `Supabase` (telemetría IA agregada)
- **Colector ligero (Python stdlib, cron/timer cada `120–300 s`):** lee incrementalmente `llm_calls.jsonl` (offset guardado en disco) y calcula agregados por `(hour_bucket, alias)`: `requests`, `ok_count`, `error_count`, `count_429`, `prompt_tokens`, `cached_tokens`, `completion_tokens`, `p50_latency_ms`, `p95_latency_ms`.
- **Privacidad:** cero texto de prompts, cero respuestas, cero API keys.
- **Render:** `POST /api/ai/usage` (token Bearer de ingesta) y `GET /api/ai/summary?hours=24` (JWT).
- **Supabase:** tabla `llm_usage_hourly` con RLS `service_role` only.
- **Valor en Next.js:** tarjeta en vivo de cuota consumida, tasa de caché (`cached_tokens / prompt_tokens`), alertas de `429` por proveedor y salud de LiteLLM.

### 3.2 `ollama-agent` → `LiteLLM (:4000)` (unificación de proveedores)
- Agregar modo `provider_backend: litellm` en `ollama-agent/app/providers.py` apuntando a `http://127.0.0.1:4000/v1` con `LITELLM_MASTER_KEY` desde entorno.
- **Beneficio:** elimina duplicación de adaptadores (`Ollama`, `NIM`, `Groq`, `Cohere`), respeta `think: false` y `num_ctx 8192` en un solo lugar, y registra **todas** las llamadas (dashboard + `dsh` + IDE + CLI) en `llm_calls.jsonl` y Jaeger.
- Mantener fallback directo a Ollama (`11434`) únicamente para modo offline/secretos cuando LiteLLM esté caído.

### 3.3 `codebase-memory` → `ollama-agent` → `Next.js`
- Nuevos endpoints read-only bajo token de nodo en Tailscale:
  - `GET /api/cbm/projects` → `codebase-memory-mcp cli list_projects`
  - `GET /api/cbm/status?project=<nombre>` → `index_status`
  - `GET /api/cbm/architecture?project=<nombre>` → `get_architecture`
  - `POST /api/cbm/search` → `search_graph` (con `name_pattern` validado y límite de resultados)
  - `POST /api/cbm/reindex` *(opcional, solo allowlist de repos POSIX)* → `index_repository`
- **No** exponer `:9749` directamente ni aceptar rutas UNC (`\\wsl.localhost\...`).

### 3.4 `dsh` → `ollama-agent` + `Tailscale Serve` → `Next.js`
- **Canal interactivo (UI):** iniciar `dsh --profile web-0.3-test --no-open --public-url https://<host>.ts.net --trusted-host <host>.ts.net` detrás de Tailscale Serve; mostrar botón de acceso y estado `ONLINE/OFFLINE` en Next.js.
- **Canal desatendido (jobs headless):**
  - `POST /api/agents/jobs` con `{ repo, brief, max_tasks, profile }` (allowlist estricta de repos, sin `git push` automático).
  - Encola un único job concurrente (evita `429` masivos en NIM como se midió en `api-health` y `refactor-codebase-memory`).
  - Ejecuta `orchestrate-feature.py` / `dsh headless`, y publica avances desde `~/.dsh/orchestrator-reports/*.jsonl` hacia Render (`POST /api/agents/runs`) y Supabase (`agent_runs`).

---

## 4. Hoja de ruta priorizada (P0 → P3)

| Fase | Entregable | Esfuerzo | Riesgo reducido |
| :--- | :--- | :---: | :--- |
| **P0 (Base segura)** | Unificar `start-dsh-clean.sh` (flag `DSH_PROFILE`, `curl --max-time 5`, limpieza NTFS) y unificar `sandbox-policy` por workspace. Reincorporar `dsh-codebase-memory-mcp` en `web-0.3-test` si se promueve. | Bajo | Evita drift entre perfiles y bucles de `Zone.Identifier`/hangs. |
| **P1 (Observabilidad IA en Next.js)** | Colector incremental `llm_calls.jsonl` → Render (`POST /api/ai/usage`) → Supabase (`llm_usage_hourly`) + panel de cuota/caché/`429` en `AiStatus.tsx`. | Medio | Visibilidad real de Ollama/NIM/Groq/Cohere desde Android sin abrir puertos locales. |
| **P2 (Backend único + CBM)** | Conectar `ollama-agent` a LiteLLM (`127.0.0.1:4000/v1`) y añadir endpoints read-only `/api/cbm/*` (envueltos por Tailscale Serve). | Medio | Un solo punto de gobierno para 4 proveedores + inspección del grafo de código desde web. |
| **P3 (Control remoto de `dsh`)** | Publicar `dsh web` vía Tailscale Serve y añadir cola secuencial de 1 worker para `orchestrate-feature.py` / `dsh headless` con registro en `agent_runs` (Supabase). | Medio-Alto | Ejecución remota segura desde móvil/web sin `429` por concurrencia ni exposición pública. |
