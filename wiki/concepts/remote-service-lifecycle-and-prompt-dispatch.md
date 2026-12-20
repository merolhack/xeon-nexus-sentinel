---
type: concept
title: "Control Remoto de Servicios y Envío de Prompts (Next.js + Tailscale + dsh + LiteLLM)"
description: "Análisis de qué servicios pueden iniciarse o detenerse desde Next.js + Tailscale Serve (Windows vs WSL2), comparativa de las 3 vías para enviar prompts a dsh o LiteLLM y checklist de activación."
tags: [nextjs, tailscale, dsh, litellm, ollama-agent, lifecycle, remote-prompts, security, roadmap]
created: 2026-12-19
updated: 2026-12-19
status: active
---

# Control Remoto de Servicios y Envío de Prompts (Next.js + Tailscale)

Análisis operativo para administrar procesos locales y enviar prompts a **`dsh`** o **`LiteLLM`** de forma remota y segura desde **Next.js (GitHub Pages)** usando **Tailscale Serve**.

> Relacionado:
> - Arquitectura en 3 planos: [unified-remote-ai-agent-stack.md](unified-remote-ai-agent-stack.md)
> - Acceso remoto y seguridad de `dsh web`: [dsh-remote-connection-and-security.md](dsh-remote-connection-and-security.md)
> - Plano de control remoto `dsh` (P3): [dsh-remote-control-plane.md](../systems/dsh-remote-control-plane.md)
> - Modo LiteLLM y bridge CBM (P2): [ollama-agent-litellm-cbm-bridge.md](../systems/ollama-agent-litellm-cbm-bridge.md)
> - Despacho previo de prompts: [remote-prompt-dispatch.md](../systems/remote-prompt-dispatch.md)

---

## 1. Línea base local verificada (2026-12-19)

| Componente | Estado detectado | Ubicación |
| :--- | :--- | :--- |
| `LiteLLM-Proxy` | `Running` (`HTTP 200` en `:4000/health/liveliness`) | Windows Task Scheduler |
| `Ollama-Serve` | Tarea `Ready`; API `HTTP 200` en `:11434/api/tags` | Windows |
| `dsh --profile web-0.3-test` | Activo (`HTTP 401` en `127.0.0.1:3080`, requiere token) | WSL2 |
| `packetstream` / `earnapp` / `telemetry-watcher` | Activos (`Up 12–15 h`) | WSL2 Docker |
| `cron.service` (`run_ai_sync.sh`) | Activo (`*/5 * * * *`, `HTTP 200` hacia Render) | WSL2 |
| Tailscale | `Stopped` (no instalado dentro de WSL) | Windows |
| `ollama-agent` (`:8765`) | Detenido; `.venv` en WSL tiene Python `3.8` sin deps | Windows / WSL2 |

---

## 2. Servicios controlables desde Next.js + Tailscale

Next.js es un export estático (`output: 'export'`). Todo arranque o detención debe ejecutarse mediante un agente local (`ollama-agent`) en **Tailscale Serve (`*.ts.net`)** con **allowlist cerrada de acciones** (nunca shell libre).

| Servicio | Host | ¿Controlable? | Riesgo | Mecanismo seguro recomendado |
| :--- | :--- | :---: | :---: | :--- |
| **`dsh headless` / `orchestrate-feature.py`** | WSL2 | **Sí (backend listo)** | Bajo | `POST /api/agents/jobs` (1 worker, `DSH_ALLOWED_REPOS`); añadir `DELETE /api/agents/jobs/{id}` (`SIGTERM`) para cancelar. |
| **`dsh web` (`:3080`)** | WSL2 | **Sí** | Bajo | Acción allowlisted que invoque `start-dsh-clean.sh` con PID file y detenga solo ese PID. |
| **Contenedores Docker (`packetstream`, `earnapp`, `telemetry-watcher`)** | WSL2 Docker | **Sí** | Bajo | `docker start/stop <nombre>` limitado a esos 3 nombres exactos. |
| **Codebase Memory UI (`:9749`)** | WSL2 | **Sí (opcional)** | Bajo | Arrancar `--ui=true --port=9749` bajo demanda y cerrar por PID. *(Los endpoints `/api/cbm/*` no requieren UI).* |
| **Sync IA (`run_ai_sync.sh`)** | WSL2 | **Sí ("Sync ahora")** | Muy bajo | Disparar ejecución inmediata (`flock -n` evita solapamientos) y leer tail de `ai_sync.log`. |
| **`Ollama-Serve` (`:11434`)** | Windows | **Sí (desde agente Windows)** | Bajo | `Start/Stop-ScheduledTask` para liberar VRAM de la RTX 4060. |
| **Jaeger (`:16686` / `:4318`)** | Windows / Docker | **Sí (opcional)** | Bajo | Encender solo durante depuración de trazas OTel. |
| **`LiteLLM-Proxy` (`:4000`)** | Windows | **Solo `restart`** | Medio | Evitar `stop` remoto para no romper `dsh`, Aider ni chat vía LiteLLM. |
| **`ollama-agent` (`:8765`)** | Windows / WSL2 | **No `stop` propio** | Alto | Detenerlo corta el propio plano de control; usar reinicio automático. |
| **Tailscale / `sshd` / Render / Supabase** | Red / Cloud | **No** | Alto | Administrar exclusivamente desde sus clientes/consolas oficiales. |
| **HP ProLiant AlmaLinux 9 (XMRig / daemon)** | Servidor físico | **Futuro** | Medio | Agente ligero separado (no reusar `collector.py` `root`) tras enrolar el nodo en Tailscale. |

### Decisión Windows vs WSL2 para `ollama-agent`
- **En Windows** (`start-ollama-agent.ps1`): controla `LiteLLM-Proxy` y `Ollama-Serve`, pero **no** ve PIDs de WSL (`dsh`) ni `~/.local/bin/codebase-memory-mcp`.
- **En WSL2** (`start-ollama-agent.sh` con venv Python `3.11+`): controla directamente **`dsh`**, **Codebase Memory**, **Docker** y **`run_ai_sync.sh`**, y alcanza **`LiteLLM` (`127.0.0.1:4000`)** y **`Ollama` (`127.0.0.1:11434`)** por `networkingMode=mirrored`.
- **Recomendación:** operar **`ollama-agent` en WSL2** como plano de control único de IA y agentes; mantener `LiteLLM-Proxy` y `Ollama-Serve` bajo Task Scheduler en Windows.

---

## 3. Comparativa de las 3 vías para enviar prompts remotamente

| Vía | Flujo | ¿Modifica disco / corre tests? | Seguridad | Uso ideal |
| :--- | :--- | :---: | :---: | :--- |
| **A. Next.js → `ollama-agent` → `LiteLLM`** *(implementado)* | Navegador (Tailscale HTTPS) → `POST /api/chat` (`litellm:<alias>`) → `:4000/v1` → Ollama / NIM / Groq / Cohere | No (solo lectura + `propose_diff`, máx. 5 archivos / 24 KB) | **Muy alta** (`LITELLM_MASTER_KEY` nunca sale del host; Gatekeeper fuerza Ollama ante secretos) | Consultas rápidas desde Android, revisión y propuestas de diff. |
| **B. Navegador → Tailscale Serve → `dsh web`** *(listo al encender Tailscale)* | Dispositivo (Tailscale HTTPS `:8443`) → `dsh --profile web-0.3-test` (`127.0.0.1:3080`) | **Sí** (`dsh-orchestrator`, editor, terminal, sesiones) | **Alta** (WireGuard TLS + pairing + token de sesión) | Desarrollo interactivo completo desde tablet, laptop remota o móvil. |
| **C. Next.js → `ollama-agent` → `dsh headless`** *(backend listo)* | Navegador (Tailscale HTTPS) → `POST /api/agents/jobs` (`{repo, brief, max_tasks}`) → 1 worker → `orchestrator-reports/` → Render/Supabase | **Sí** (autónomo con `verify_cmd`, allowlist de archivos, sin `git push`) | **Alta** (allowlist `DSH_ALLOWED_REPOS`, concurrencia `1` anti-`429`, timeout `900 s`) | Disparar tareas atómicas desde móvil y consultar resultado luego en `AgentRunsPanel`. |

### Anti-patrones prohibidos
- **No** llamar a `LiteLLM (:4000)` desde el navegador ni guardar `LITELLM_MASTER_KEY` en `localStorage`.
- **No** transportar prompts ni código privado a través de Render o Supabase.
- **No** abrir `3080`, `4000`, `8765`, `9749` ni `11434` en el router ni habilitar `Tailscale Funnel`.

---

## 4. Checklist de ejecución (próxima sesión)

1. Encender **Tailscale** en Windows (y Android) y ejecutar:
   ```powershell
   powershell -ExecutionPolicy Bypass -File scripts/setup-tailscale-serve-ai.ps1 -Apply
   ```
2. Crear un **venv Python `3.11+` en WSL** para `ollama-agent` (`fastapi`, `uvicorn`, `httpx`) y levantarlo con `scripts/start-ollama-agent.sh`.
3. Reiniciar **`dsh web`** con `--no-open --public-url https://<tu-nodo>.<tailnet>.ts.net:8443 --trusted-host <tu-nodo>.<tailnet>.ts.net:8443` y guardar esa URL (**sin `?token=`**) en `AgentRunsPanel`.
4. Elegir qué extensión de UI implementar (1 fase por conversación):
   - **Opción 1:** Formulario en `AgentRunsPanel.tsx` para enviar jobs a `POST /api/agents/jobs` + botón cancelar (`DELETE`).
   - **Opción 2:** Selector explícito de alias `litellm:<alias>` en `OllamaConsole.tsx`.
   - **Opción 3:** Panel `ServicesControlPanel.tsx` + `/api/services/{name}/{start|stop|restart}` allowlisted en `ollama-agent` (`dsh-web`, Docker `passive-income`, `cbm-ui`, `sync`).
