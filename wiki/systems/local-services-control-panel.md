---
type: system
title: "Control de Servicios Locales Allowlisted (ollama-agent + Next.js)"
description: "Módulo ollama-agent/app/services_ctl.py, endpoints /api/services y /api/services/{name}/{action} con allowlist cerrada (sin shell libre) y panel ServicesControlPanel.tsx en Next.js."
tags: [ollama-agent, nextjs, docker, dsh, services, allowlist, security, fase-2]
created: 2026-12-19
updated: 2026-12-19
status: active
---

# Control de Servicios Locales Allowlisted (Fase 2)

Permite consultar y operar servicios locales seguros de WSL2 desde **Next.js** a través de `ollama-agent` (loopback `127.0.0.1:8765` en desarrollo; Tailscale Serve `*.ts.net` al activarse) sin abrir shells arbitrarias ni permitir detener infraestructura crítica.

> Relacionado:
> - Matriz de servicios controlables: [remote-service-lifecycle-and-prompt-dispatch.md](../concepts/remote-service-lifecycle-and-prompt-dispatch.md)
> - Bridge LiteLLM + CBM: [ollama-agent-litellm-cbm-bridge.md](ollama-agent-litellm-cbm-bridge.md)
> - Plano de control remoto `dsh`: [dsh-remote-control-plane.md](dsh-remote-control-plane.md)

---

## 1. Allowlist estricta (`ollama-agent/app/services_ctl.py`)

| Servicio | Tipo | Acciones permitidas | Mecanismo |
| :--- | :--- | :--- | :--- |
| `packetstream` | `docker` | `start`, `stop`, `restart` | `docker <action> packetstream` (`shell=False`, timeout `10 s`) |
| `earnapp` | `docker` | `start`, `stop`, `restart` | `docker <action> earnapp` (`shell=False`, timeout `10 s`) |
| `telemetry-watcher` | `docker` | `start`, `stop`, `restart` | `docker <action> telemetry-watcher` (`shell=False`, timeout `10 s`) |
| `dsh-web` | `process` | `start`, `stop`, `restart` | `start-dsh-clean.sh --no-open` con PID file `~/.local/state/xeon-nexus/dsh-web.pid` (`SIGTERM` solo al PID administrado) |
| `ai-sync` | `script` | `start`, `restart` | `scripts/run_ai_sync.sh` (`flock -n`, timeout `25 s`) |

**Excluidos por seguridad (`403 Forbidden`):** `ollama-agent`, `Tailscale`, `sshd`, `cron` y cualquier servicio o acción fuera de `ALLOWED_ACTIONS`.

---

## 2. Endpoints e integración Next.js

- **Backend (`ollama-agent/app/main.py`):**
  - `GET /api/services` (requiere Bearer `OLLAMA_AGENT_TOKEN`)
  - `POST /api/services/{service_name}/{action}` (`403` servicio no permitido, `400` acción inválida, `502` error de ejecución/timeout)
- **Frontend (`dashboard/src/lib/ollama.ts` + `dashboard/src/components/ServicesControlPanel.tsx`):**
  - Montado en `dashboard/src/app/page.tsx` después de `AgentRunsPanel`.
  - Reutiliza el perfil activo guardado en `localStorage` (`http://127.0.0.1:8765` en local o `https://<nodo>.<tailnet>.ts.net` al activar Tailscale).
