---
type: guide
title: "Operaciones Comunes Multi-Stack: Prompts, Ejecutores Web y Combinaciones dsh-orchestrator"
description: "Matriz vigente de prompts para las 8 operaciones recurrentes (WordPress, Node.js, Python), compatibilidad de repos en /home/merolhack/fl y benchmark empírico Planner/Executor en dsh-orchestrator."
tags: [runbook, common-operations, dsh, orchestrator, litellm, ollama-agent, wordpress, nodejs, python, bdd]
created: 2026-12-20
updated: 2026-12-20
status: active
sources:
  - wiki/raw/common-operations.md
related:
  - wiki/guides/remote-operations-p0-p2-checklist.md
  - wiki/concepts/dsh-litellm-troubleshooting-and-quirks.md
  - wiki/systems/dsh-orchestrator-plugin.md
---

# Operaciones Comunes Multi-Stack (Prompts y Ejecutores)

Versión vigente destilada de [common-operations.md](../raw/common-operations.md), adaptada al plano de control privado (**Next.js → Tailscale Serve → `ollama-agent` / `LiteLLM` / `dsh`**).

> **Regla base:** **Render Cloud Relay** es solo observabilidad JWT (`GET /api/snapshot`, `/api/ai/summary`, `/api/agents/runs`). Nunca despacha prompts ni shell.

---

## 1. Prompts por operación y ejecutor (WordPress / Node.js / Python)

| # | Operación | Ejecutor | Prompt / Acción |
| :--- | :--- | :--- | :--- |
| **1** | Actualizar índice Codebase Memory | **`dsh`** (`POST /api/agents/jobs`) · *lectura:* `ollama-agent` `GET /api/cbm/*` | `Actualiza el índice de Codebase Memory del repo actual (/home/merolhack/fl/<repo>). Usa primero MCP cbm_* (index_status, index_repository); si no responde, ejecuta /home/merolhack/.local/bin/codebase-memory-mcp cli index_repository con ruta POSIX. Reporta nodos, aristas y estado final sin modificar archivos.` |
| **2** | Levantar contenedor Docker | **`ollama-agent`** (`POST /api/services/{name}/{action}`) para `packetstream`, `earnapp`, `telemetry-watcher` · **`dsh`** para `docker compose` de repos | `Levanta el stack Docker del repo (docker compose up -d --wait), verifica docker ps y comprueba con curl --max-time 5 que el servicio HTTP responda 200. Si fue prueba temporal, ejecuta docker compose down -v --remove-orphans.` |
| **3** | Actualizar archivo `.md` | **Diff seguro:** **`LiteLLM`** (`mode: propose_diff`) · **Escritura real:** **`dsh`** | **LiteLLM:** `Genera un diff unificado para añadir una sola línea al final de wiki/log.md con formato "## [YYYY-MM-DD] update | <resumen breve>". No reescribas el archivo completo.`<br>**dsh:** mismo objetivo + `verifica con git diff --stat wiki/log.md y limpia Zone.Identifier con python3 scripts/clean_ntfs_zones.py. No hagas commit.` |
| **4** | Realizar `git status` | **`dsh`** · *metadata rápida:* `ollama-agent` `GET /api/projects` | `Ejecuta git status --short, git diff --stat y git log -3 --oneline. Reporta archivos modificados, sin rastrear y últimos 3 commits. No hagas commit ni push.` |
| **5** | Revisar servicio en Windows 11 | **Parcial:** `ollama-agent` `GET /api/models` · **Completo:** PowerShell local | `Verifica desde Windows PowerShell que LiteLLM-Proxy y Ollama-Serve estén Running y que http://127.0.0.1:4000/health/liveliness y http://127.0.0.1:11434/api/tags devuelvan 200. No reiniciar tareas Windows desde WSL.` |
| **6** | Revisar servicio en WSL | **`ollama-agent`** `GET /api/services` (5 servicios allowlisted) · `:9749`: **`dsh`** | `ServicesControlPanel.tsx` / `GET /api/services` cubre `packetstream`, `earnapp`, `telemetry-watcher`, `dsh-web` y `ai-sync`. Para `:9749`: `curl --max-time 5 http://127.0.0.1:9749/` y `ps aux`. |
| **7** | Revisar procesos en Windows 11 | **Manual en PowerShell** *(WSL2 no debe invocar `powershell.exe`)* | `Get-CimInstance Win32_Process` (`litellm\|ollama`), `netstat -ano \| findstr :4000` (1 solo PID), `findstr :11434` y `nvidia-smi`. |
| **8** | Revisar procesos en WSL | **`dsh`** | `Lista procesos en WSL relacionados con dsh, litellm, codebase-memory, chrome y playwright. Verifica qué escucha en :9749 y :3080 sin matar procesos.` |

---

## 2. Compatibilidad verificada de repos en `/home/merolhack/fl/` (2026-12-20)

| Repo | CBM indexado (nodos / aristas) | Rama | `AGENTS.md` | `dirty` | En `DSH_ALLOWED_REPOS` por defecto |
| :--- | :--- | :---: | :---: | :---: | :---: |
| `cadensa-web` | `home-merolhack-fl-cadensa-web` (`3,125` / `6,556`) | `main` | `18.9 KB` | `0` | ❌ Requiere añadirlo en `.env` |
| `freelancemexico` | `home-merolhack-fl-freelancemexico` (`19,613` / `55,771`) | `main` | **`35.4 KB`** | **`7`** | ❌ + limpiar repo y usar modelo 131K |
| `dqro.mx` | `home-merolhack-fl-dqro.mx` (`38,789` / `50,732`) | `main` | `20.2 KB` | `0` | ❌ *(es `workspaceRoot` global en `~/.dsh/cordis.patch.yml`)* |
| `xeon-nexus-sentinel` | `home-merolhack-fl-xeon-nexus-sentinel` (`2,691` / `4,876`) | `main` | `9.9 KB` | `3` | ✅ |
| `agent-orchestration-bench` | `home-merolhack-fl-agent-orchestration-bench` (`845` / `1,619`) | `main` | `10.6 KB` | `2` | ✅ |

| **16 repos Git en `/home/merolhack/fl`** | `acurast`, `agent-orchestration-bench`, `amazon-kdp-book-2026`, `cadensa-web`, `dqro.mx`, `freelancemexico`, `gcp-ace-interactive-study-guide`, `hivepress`, `mach-playbook`, `merolhack.github.io`, `notebooklm-mcp`, `pressvitals-pay-with-codi`, `pressvitals-site-auditor`, `sat-fiscal-toolkit`, `servicio-pineda.com`, `xeon-nexus-sentinel` | ✅ **Habilitados en `.env`** (`DSH_ALLOWED_REPOS`, `2026-12-20`) |

**Excluidos intencionalmente (sin `.git`):** `aider-cli`, `frutadeshidratada`, `github`, `open-fiscal-mx`, `pan.senado.gob.mx` (`orchestrate-feature.py` depende de `git status --porcelain` y commits atómicos).

### Impacto en rendimiento y seguridad (`DSH_ALLOWED_REPOS`)
- **Performance:** **impacto prácticamente nulo.** En `ollama-agent/app/dsh_runner.py`, `parse_allowed_repos()` carga la lista **una sola vez al iniciar** en un `frozenset`; `start_job()` valida en **O(1)**; `list_jobs()` solo añade ~300 bytes JSON; y la concurrencia permanece limitada a **1 worker secuencial** (sin aumento de CPU, RAM, VRAM ni RPM hacia LiteLLM/NIM).
- **Seguridad:** ampliar a los 16 repos aumenta el radio de impacto si se comprometiera `OLLAMA_AGENT_TOKEN` (mitigado por Bearer auth, Tailscale Serve `tailnet only`, bloqueo de `git push` y 1 worker).
- **Hallazgo crítico (`sandbox-policy`):** `~/.dsh/cordis.patch.yml` fija globalmente `sandbox-policy.workspaceRoot = /home/merolhack/fl/dqro.mx`. Al trabajar con todos los repos bajo `/home/merolhack/fl`, conviene actualizarlo a `/home/merolhack/fl` (con respaldo previo) o verificar con `--dump-config` antes de escribir.

---

## 3. Benchmark empírico `dsh-orchestrator` (`Planner` → `Executor`, 2026-12-20)

Estado actual en `~/.dsh/profiles/web-0.3-test/cordis.patch.yml`: **`enabled: true`**, `planner: nemotron-super-vl-nvidia` *(actualizado el `2026-12-20` desde `cohere-command-a-plus`; respaldo en `.bak-20261220`)*, `executor: nemotron-lightning-nvidia` (`maxTokens: 16384`).

### Resultados en vivo vía LiteLLM (`127.0.0.1:4000`)

| Rol | Modelo | HTTP | Tiempo | Resultado clave | Recomendación |
| :--- | :--- | :---: | :---: | :--- | :--- |
| **Planner** | `nemotron-super-vl-nvidia` | `200` | **`6.41 s`** | **`valid_json=True`**, `176` chars | 🏆 **Recomendado** (cloud, JSON estricto, 131K ctx) |
| **Planner** | `qwen3-agent-no-think` | `200` | `12.65 s` *(frío)* | **`valid_json=True`**, `193` chars | 🥈 **Alternativa local** (solo repos con `AGENTS.md` pequeño ≤ 8K) |
| **Planner** | `cohere-command-a-plus` *(actual)* | `200` | `5.42 s` | **`valid_json=False`**, `1,852` chars | ⚠️ Evitar para planes JSON / edición (verboso y tags `<co>`) |
| **Planner** | `kimi-k3-pro-nvidia` | `0` | `30.03 s` | `ReadTimeout` | ⚠️ Lento en NIM free (`60–120+ s` TTFB) |
| **Executor** | `nemotron-lightning-nvidia` | `200` | `17.77 s` | **`chars=0` con `max_tokens=1024`** (`reasoning=True`) | ✅ Mantener en `dsh` **solo** con `maxTokens >= 4096` (`16384` en perfil) |

**Sinergia con Antigravity Remote Control:** usar **Antigravity Remote Control** para decisiones multi-archivo, commits, cambios en `.env`/Windows y revisión visual; delegar a **`dsh-orchestrator`** (`nemotron-super-vl-nvidia` → `nemotron-lightning-nvidia`) las tareas atómicas y repetitivas en repos limpios con allowlist, y a **`ollama-agent` / `LiteLLM`** las consultas read-only y `propose_diff`.
