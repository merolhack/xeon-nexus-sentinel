---
type: system
title: "Plano de Control Remoto de dsh (Cola Secuencial + Supabase + Next.js)"
description: "Implementación P3: runner secuencial de 1 worker para orchestrate-feature.py en ollama-agent, migración agent_runs en Supabase, endpoints /api/agents/runs en Cloud Relay, sincronizador y panel AgentRunsPanel.tsx."
tags: [dsh, remote-control, supabase, render, nextjs, tailscale, p3, orchestration]
created: 2026-12-19
updated: 2026-12-19
status: active
---

# Plano de Control Remoto de `dsh` (Fase P3)

Habilita monitoreo y disparo controlado de tareas headless (`orchestrate-feature.py` / `dsh headless`) desde el ecosistema **Xeon-Nexus-Sentinel** sin exponer shells ni puertos locales a Internet público y evitando tormentas de HTTP `429` en NVIDIA NIM.

> Relacionado:
> - Arquitectura en 3 planos: [unified-remote-ai-agent-stack.md](../concepts/unified-remote-ai-agent-stack.md)
> - Scripts `~/.dsh/`: [dsh-local-scripts-and-automation.md](dsh-local-scripts-and-automation.md)
> - Observabilidad IA (P1): [ai-usage-observability-pipeline.md](ai-usage-observability-pipeline.md)
> - `ollama-agent` LiteLLM + CBM (P2): [ollama-agent-litellm-cbm-bridge.md](ollama-agent-litellm-cbm-bridge.md)

---

## 1. Componentes implementados

| Capa | Archivo | Función |
| :--- | :--- | :--- |
| **Migración Supabase** | `supabase/migrations/20261219174000_add_agent_runs.sql` | Tabla `public.agent_runs` (`PK run_id`), RLS habilitado, solo `service_role`. |
| **Cloud Relay store** | `cloud-relay/app/store.py` | `AgentRunsStore` acotado (`MAX_RUNS = 200`). |
| **Cliente Supabase** | `cloud-relay/app/supabase_client.py` | `sync_agent_runs()` y `get_agent_runs(limit)`. |
| **API Relay** | `cloud-relay/app/main.py` | `POST /api/agents/runs` (Bearer `METRICS_API_TOKEN`) y `GET /api/agents/runs` (JWT). |
| **Runner secuencial** | `ollama-agent/app/dsh_runner.py` | `DshSequentialRunner`: allowlist `DSH_ALLOWED_REPOS`, **máx. 1 worker** (`409 Conflict` si ocupado), sin `shell=True`, sin `git push`, timeout `900 s`, cancelación limpia `cancel_job()` (`SIGTERM`). |
| **Endpoints `ollama-agent`** | `ollama-agent/app/main.py` | `GET /api/agents/runs`, `GET /api/agents/jobs`, `POST /api/agents/jobs` (`202 Accepted`), `DELETE /api/agents/jobs/{job_id}` (`404`/`409`). CORS habilitado para `GET`, `POST`, `DELETE`. |
| **Sincronizador stdlib** | `scripts/sync_dsh_runs.py` | Lee `~/.dsh/orchestrator-reports/*.jsonl` y publica metadatos a `/api/agents/runs` (`timeout=10 s`, `--dry-run`). |
| **Dashboard Next.js** | `dashboard/src/components/AgentRunsPanel.tsx` + `dashboard/src/lib/ollama.ts` | Lista ejecuciones sincronizadas, vincula URL privada Tailscale de `dsh web` (sin `?token=`) e incluye formulario **Lanzar job dsh** (`POST /api/agents/jobs`) y botón **Cancelar activo** (`DELETE /api/agents/jobs/{id}`). |

---

## 2. Garantías de seguridad

- **Cero ejecución pública desde Render:** `Render` solo almacena y muestra metadatos (`agent_runs`). El disparo real de `orchestrate-feature.py` ocurre exclusivamente a través de `ollama-agent` en la red privada **Tailscale Serve**.
- **Allowlist cerrada por defecto:** si `DSH_ALLOWED_REPOS` no está definida, `POST /api/agents/jobs` rechaza cualquier solicitud con `403 Forbidden`.
- **Concurrencia = 1:** previene saturación de cuota compartida (~40 RPM NIM) evidenciada en `agent-orchestration-bench` (`api-health`, `refactor-codebase-memory`).
- **Higiene de tokens:** el campo de enlace Tailscale en `AgentRunsPanel.tsx` advierte no incluir `?token=` en la URL guardada en `localStorage`.

---

## 3. Estado desplegado en producción (2026-12-19)

- **Supabase (`rjnjdkkwsoxhgievxnjn`):** migración `20261219174809_add_agent_runs` aplicada (`0 WARN / 0 ERROR`).
- **Render Cloud Relay:** `GET /api/agents/runs` desplegado (`401` sin JWT).
- **Carga inicial verificada en `public.agent_runs`:** `1` fila (`20261218-081231-t1`, `dsh-orchestrator`, `status: ok`, `elapsed_s: 220.5`, `changed_files: ["README.md"]`).

## 4. Publicación recomendada de `dsh web` en Tailscale Serve

Automatizada con `scripts/setup-tailscale-serve-ai.ps1` (modo simulación por defecto; usar `-Apply` cuando Tailscale esté en estado `Running`):

- `https://<tu-nodo>.<tailnet>.ts.net` → `http://127.0.0.1:8765` (`ollama-agent`)
- `https://<tu-nodo>.<tailnet>.ts.net:8443` → `http://127.0.0.1:3080` (`dsh web`, pegar **sin `?token=`** en `AgentRunsPanel`)

```bash
DSH_PROFILE=web-0.3-test ~/.dsh/scripts/start-dsh-clean.sh \
  --no-open \
  --public-url https://<tu-nodo>.<tailnet>.ts.net:8443 \
  --trusted-host <tu-nodo>.<tailnet>.ts.net:8443
```
