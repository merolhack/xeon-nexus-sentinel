---
type: runbook
title: "Operaciones comunes: Codebase Memory, Docker, Git, servicios y procesos"
description: "Prompts y comandos reutilizables para las 8 operaciones recurrentes en WSL y Windows del stack DSH + LiteLLM + Ollama."
tags: [runbook, operaciones, codebase-memory, docker, git, wsl, windows, litellm, ollama, historical]
timestamp: 2026-12-20T00:00:00Z
status: historical
archived_at: 2026-12-20
superseded_by:
  - wiki/guides/common-operations-prompts-and-executors.md
sources:
  - "wiki/runbooks/full-stack-startup-guide.md"
  - "wiki/runbooks/dsh-anti-loop-and-boundaries.md"
  - "wiki/runbooks/dsh-all-models-litellm.md"
related:
  - "wiki/runbooks/full-stack-startup-guide.md"
  - "wiki/runbooks/dsh-anti-loop-and-boundaries.md"
  - "wiki/runbooks/antigravity-sdk-litellm-bridge.md"
---

> **Estado:** Documento **histórico** (conservado sin borrado como referencia base). La versión vigente, adaptada al plano de control web (`ollama-agent`, `LiteLLM`, `dsh`) y multi-stack (WordPress, Node.js, Python), fue ingerida en [common-operations-prompts-and-executors.md](../guides/common-operations-prompts-and-executors.md).

# Operaciones Comunes

Prompts reutilizables para el agente y comandos reales por entorno (WSL vs Windows).
Aplican las reglas de `dsh-anti-loop-and-boundaries.md` y `full-stack-startup-guide.md`.

## 0. Reglas generales aplicables a todos los prompts

- Maximo 2 intentos por comando; si falla, reportar bloqueo y cambiar de enfoque.
- WSL nunca ejecuta `wsl -d ...`, `powershell.exe` ni `cmd.exe` directo. Si necesita Windows, usar wrappers `~/bin/win-ps`, `~/bin/win-ps-file` o `~/bin/win-svc`.
- No imprimir `.env` ni claves; validar con `grep -c '^KEY=.'`.
- No hacer commit ni push salvo indicacion explicita del usuario.
- Limpiar `*:Zone.Identifier` antes de cualquier commit.
- Cambios del lado Windows (config.yaml, .env, servicios) son responsabilidad del usuario o Antigravity IDE; no de `dsh`.

## 1. Actualizar indice en Codebase Memory

Prompt:
> Actualiza el indice de Codebase Memory del repo actual. Usa primero MCP `cbm_*` (`index_status`, `index_repository`); si no responde, invoca el CLI directamente (nunca `wsl -d ...`). Reporta nodos/aristas y estado final.

Comando (WSL, sin cuota LLM):

```bash
/home/merolhack/.local/bin/codebase-memory-mcp cli index_repository \
  '{"repo_path":"/home/merolhack/fl/<repo>"}'
```

## 2. Levantar contenedor Docker

Prompt:
> Levanta el stack Docker del repo (`docker compose up -d --wait`), verifica `docker ps` y que el servicio HTTP responda 200. Al terminar, ejecuta `docker compose down -v --remove-orphans` y reporta estado final.

Comandos (WSL):

```bash
cd ~/fl/<repo>
docker compose up -d --wait
docker ps
curl -s -o /dev/null -w "%{http_code}\n" http://localhost:8085/
# ... trabajo ...
docker compose down -v --remove-orphans
```

## 3. Actualizar archivo `.md`

Prompt:
> Anade una sola linea al final de `wiki/log.md` con formato `## [YYYY-MM-DD] <verbo> | <resumen breve>`. No reescribas el archivo completo. Verifica con `git diff --stat wiki/log.md` que solo se anadio esa linea.

Comando (WSL):

```bash
printf '\n## [%s] update | %s\n' "$(date +%F)" "resumen breve" >> wiki/log.md
git diff --stat wiki/log.md
```

Para `wiki/INDEX.md` usar edicion acotada a la fila exacta; nunca `cat >` del archivo entero.

## 4. Realizar git status

Prompt:
> Ejecuta `git status --short`, `git diff --stat` y `git log -3 --oneline`. Reporta archivos modificados, pendientes de commit y ultimos 3 commits. No hagas commit ni push salvo indicacion explicita.

Comandos (WSL):

```bash
git status --short
git diff --stat
git log -3 --oneline
```

## 5. Revisar servicio en Windows 11

Prompt:
> Verifica que las tareas programadas `LiteLLM-Proxy` y `Ollama-Serve` esten `Running` y que sus endpoints devuelvan 200. Si LiteLLM no responde, reportalo pero no intentes reiniciarlo desde WSL.

Comandos (PowerShell):

```powershell
Get-ScheduledTask -TaskName "LiteLLM-Proxy" | Select-Object TaskName, State
Get-ScheduledTask -TaskName "Ollama-Serve"  | Select-Object TaskName, State
curl.exe -s -o NUL -w "%{http_code}\n" http://127.0.0.1:4000/health/liveliness
curl.exe -s -o NUL -w "%{http_code}\n" http://127.0.0.1:11434/api/tags
```

Desde WSL via wrapper:

```bash
~/bin/win-svc get LiteLLM-Proxy
~/bin/win-svc get Ollama-Serve
```

Usar `/health/liveliness`, no `/health`.

## 6. Revisar servicio en WSL

Prompt:
> Verifica el estado de los servicios en WSL: `docker`, UI de Codebase Memory (`:9749`) y `dsh web` (`:3080`). Reporta que responde y que procesos estan activos.

Comandos (WSL):

```bash
docker ps
curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:9749/
curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:3080/
ps aux | grep -E 'dsh|codebase-memory' | grep -v grep
```

## 7. Revisar procesos en Windows 11

Prompt:
> Lista los procesos de Windows relacionados con `litellm` y `ollama`, muestra que escucha en `:4000` y `:11434`, y verifica el uso de VRAM con `nvidia-smi`.

Comandos (PowerShell):

```powershell
Get-CimInstance Win32_Process |
  Where-Object { $_.CommandLine -match 'litellm|ollama' } |
  Select-Object ProcessId, Name, CommandLine
netstat -ano | findstr :4000
netstat -ano | findstr :11434
nvidia-smi
```

`netstat` debe mostrar un solo PID en `:4000`; si hay varios, son procesos huerfanos.

## 8. Revisar procesos en WSL

Prompt:
> Lista los procesos en WSL relacionados con `dsh`, `litellm`, `codebase-memory`, `chrome` y `playwright`. Verifica que escucha en `:9749` y `:3080` y si hay procesos colgados.

Comandos (WSL):

```bash
ps aux | grep -E 'dsh|litellm|codebase-memory|chrome|playwright' | grep -v grep
lsof -i :9749
lsof -i :3080
```

Matar UI vieja de Codebase Memory:

```bash
pkill -f "codebase-memory-mcp.*--ui=true"
```

El servidor MCP por `stdio` no se ve afectado.