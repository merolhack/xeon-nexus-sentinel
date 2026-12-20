---
title: "Resumen Operativo, Lecciones Aprendidas y Mejores Prácticas: Stack Local y Cloud (DSH + LiteLLM + Ollama + NIM + MCP)"
description: "Guía consolidada de arquitectura, configuración, errores resueltos y estándares de operación para el entorno de desarrollo e inferencia local/nube."
tags: [dsh, litellm, ollama, nvidia-nim, groq, cohere, codebase-memory, antigravity, wsl, windows, orquestacion, lessons-learned, historical]
timestamp: 2026-12-20
status: historical
archived_at: 2026-12-20
superseded_by:
  - wiki/concepts/dsh-litellm-troubleshooting-and-quirks.md
  - wiki/systems/agent-orchestration-bench.md
  - wiki/systems/deepseek-harness-dsh.md
---

> **Estado:** Documento **histórico** multi-proyecto (conservado sin borrado como registro de revisiones previas). Lo aplicable a `xeon-nexus-sentinel` fue ingerido de forma modular en [dsh-litellm-troubleshooting-and-quirks.md](../concepts/dsh-litellm-troubleshooting-and-quirks.md). Se omiten/reemplazan aquí los ajustes incompatibles con `AGENTS.md` (ej. limpieza NTFS con `find -delete` → usar `scripts/clean_ntfs_zones.py`, y `MAX_NON_OFFLINE_PROMPT_BYTES=8192` → rige `≤ 1.5 KB` para prompts sin secretos en `ollama-local`).

# Resumen Operativo y Lecciones Aprendidas del Stack

Este documento consolida todo lo revisado, depurado y validado en el entorno híbrido **Windows + WSL Ubuntu-20.04**, con foco en `agent-orchestration-bench`, `freelancemexico`, `dqro.mx` y el ecosistema **DeepSeek Harness (DSH) + LiteLLM + Ollama + NVIDIA NIM + Groq + Cohere**.

---

## Indice

1. [Arquitectura General](#1-arquitectura-general)
2. [Servicios en Windows: Ollama, LiteLLM y Docker](#2-servicios-en-windows-ollama-litellm-y-docker)
3. [Modelos Activos y Enrutamiento](#3-modelos-activos-y-enrutamiento)
4. [DeepSeek Harness (DSH): Versiones, Perfiles y Migración](#4-deepseek-harness-dsh-versiones-perfiles-y-migracion)
5. [Orquestación en DSH: Plugin Nativo vs Script Externo](#5-orquestacion-en-dsh-plugin-nativo-vs-script-externo)
6. [Codebase Memory MCP y el Bucle del Watcher de Git](#6-codebase-memory-mcp-y-el-bucle-del-watcher-de-git)
7. [Antigravity IDE, SDK y Puente de Autenticación](#7-antigravity-ide-sdk-y-puente-de-autenticacion)
8. [Imagen y Video: Qué Funciona y Qué No](#8-imagen-y-video-que-funciona-y-que-no)
9. [Benchmarks Realizados y Conclusiones](#9-benchmarks-realizados-y-conclusiones)
10. [Lecciones Aprendidas (Errores y Soluciones)](#10-lecciones-aprendidas-errores-y-soluciones)
11. [Mejores Prácticas Operativas y Reglas Anti-Bucle](#11-mejores-practicas-operativas-y-reglas-anti-bucle)
12. [Runbooks: Arranque Limpio y Comandos de Referencia](#12-runbooks-arranque-limpio-y-comandos-de-referencia)

---

## 1. Arquitectura General

```text
+-------------------------------------------------------------------+
| WINDOWS HOST (32 GB RAM / RTX 4060 8GB)                           |
|                                                                   |
|  [Tarea Programada: Ollama-Serve]  -> 127.0.0.1:11434             |
|  [Tarea Programada: LiteLLM-Proxy] -> 127.0.0.1:4000 (/v1)        |
|      +-- custom_callbacks.py -> logs/llm_calls.jsonl              |
|      +-- config.yaml (proveedores y alias)                        |
|  [Docker Desktop] -> integracion WSL Ubuntu-20.04                 |
|  [Antigravity IDE (nativo)] -> MCPs locales/remotos               |
+-------------------------------+-----------------------------------+
                                | (networkingMode=mirrored / 127.0.0.1)
+-------------------------------v-----------------------------------+
| WSL UBUNTU-20.04 (15 GiB RAM)                                     |
|                                                                   |
|  Node 24 (nvm) + DSH 0.3.0-rc.4 (perfil web-0.3-test)             |
|    +-- @aiwayds/dsh-orchestrator (Planner -> Executor -> Review)  |
|  DSH 0.2.2-rc.5 estable (perfil web original si se conserva)      |
|  codebase-memory-mcp 0.9.0 (stdio; UI opcional en :9749)          |
|  Scripts propios:                                                 |
|    - ~/.dsh/scripts/start-dsh-clean.sh                            |
|    - ~/.dsh/scripts/orchestrate-feature.py                        |
|    - ~/.dsh/scripts/migrate_dsh_llm_pi_ai.py                      |
|  Repos: ~/fl/agent-orchestration-bench, freelancemexico, dqro.mx  |
+-------------------------------------------------------------------+
```

**Principio rector:** todas las peticiones LLM pasan por **LiteLLM (`:4000`)**. DSH, scripts y SDK consumen un único gateway OpenAI-compatible; nunca se conecta cada cliente directo a múltiples proveedores.

---

## 2. Servicios en Windows: Ollama, LiteLLM y Docker

### Ollama (`127.0.0.1:11434`)
- Debe correr en Windows (no WSL) para evitar competir por los 8 GB de VRAM con procesos de WSL.
- Modelo local principal: `qwen3:8b-agent`.
- **Ajuste crítico de VRAM (`num_ctx`):**
  - `16384` provocó offload híbrido (`20%/80% CPU/GPU`, 7.8 GB) y OOM intermitente (`cudaMalloc failed: out of memory`).
  - **Sweet spot verificado:** `PARAMETER num_ctx 8192` -> ~6.2 GB VRAM al **100% GPU**, dejando ~1.8 GB de margen.
  - `4096` se usó en el MCP por defecto (`options.num_ctx: 4096`).
- **Variables de entorno recomendadas si se usa 8192+:** `OLLAMA_FLASH_ATTENTION=1`, `OLLAMA_KV_CACHE_TYPE=q8_0`.
- **Seguridad:** evitar `OLLAMA_HOST=0.0.0.0` con `OLLAMA_ORIGINS=*`; usar `127.0.0.1:11434` salvo necesidad de red y firewall.
- **Limitación importante:** Ollama en Windows **no genera imágenes ni video** (la ruta `x/imagegen` dependía de MLX/macOS y fue retirada en 0.40+). `qwen3-vl:8b-instruct` solo entiende imágenes (VLM), no las crea.

### LiteLLM Proxy Nativo de Windows (`127.0.0.1:4000`)
- Ejecutado como tarea programada `LiteLLM-Proxy` mediante `run-litellm-daemon.ps1`.
- **Fix obligatorio de encoding:** definir `PYTHONIOENCODING=utf-8` y `PYTHONUTF8=1` para evitar `UnicodeEncodeError` en `cp1252` al imprimir el banner sin consola.
- **Health check real:** usar `http://127.0.0.1:4000/health/liveliness` (debe devolver `200 "I'm alive!"`). El endpoint `/health` simple no es fiable para los scripts.
- **Problema `drop_params: true`:** con el adaptador `ollama_chat/`, LiteLLM descarta `num_ctx` pasado en `extra_body` u `options`. La solución es fijar `num_ctx` en el **Modelfile de Ollama**.
- **Limpieza de procesos huérfanos:**
  - `Stop-ScheduledTask -TaskName "LiteLLM-Proxy"` no siempre mata los hijos `python.exe/litellm.exe`.
  - Antes de reiniciar, verificar `netstat -ano | findstr :4000` y matar el PID antiguo con `Stop-Process -Id <PID> -Force`.
  - Tras arrancar, comprobar que solo hay **un** PID escuchando en `:4000`.

### Docker Desktop + WSL
- Error `ERROR_NETNAME_DELETED` en la integración con `Ubuntu-20.04`: fallo transitorio del pipe de WSL2 al hacer `wsl --shutdown` con Docker abierto.
- **Protocolo limpio:** cerrar Docker Desktop (Quit) antes de `wsl --shutdown`; desactivar Kubernetes en Docker Settings si no se usa (ahorra ~4–6 GB RAM); si persiste, probar `networkingMode=NAT` en `.wslconfig` frente a `mirrored`.
- Validación desde WSL: `docker info` y `docker ps` deben funcionar; para el usuario aislado `bench`, añadir `sudo usermod -aG docker bench` solo si realmente se necesita la tarea `wp-plugin-docker`.

---

## 3. Modelos Activos y Enrutamiento

Todos expuestos por LiteLLM (`/v1/models`):

| Alias LiteLLM | Proveedor / Modelo real | Contexto | Notas operativas |
| :--- | :--- | :---: | :--- |
| `qwen3-agent-no-think` | Ollama local `qwen3:8b-agent` | 8192 | `think: false`; barato/local; evitar como Executor en repos con `AGENTS.md` gigante |
| `kimi-k3-pro-nvidia` | NIM `moonshotai/kimi-k3.1-pro` | 131072 | En NIM free puede tardar 60–120+ s en primer token y cortar stream a 300 s |
| `nemotron-super-vl-nvidia` | NIM `nvidia/nemotron-3.5-super-vl-120b-a12b` | 131072 | Multimodal/visión + texto |
| `nemotron-lightning-nvidia` | NIM `nvidia/nemotron-3.5-lightning-30b-a3b` | 131072 | **Modelo más estable** para trabajo general y Executor |
| `groq-gpt-oss-120b` | Groq `openai/gpt-oss-120b` | 131072 | Límite real **8K TPM**: solo prompts muy cortos; riesgo de 429 |
| `cohere-command-a-plus` | Cohere `command-a-plus-05-2026` (vía `openai/` + `/compatibility/v1`) | 436000 | Free tier; **emite etiquetas `<co>...</co: 4:[0]>` al leer/escribir**; no usar como Planner/Executor en edición de archivos |

**Reglas de routing:**
- **Nunca** usar `openai/` para Groq; usar `groq/openai/gpt-oss-120b` para evitar HTTP 400 por `reasoning_content`.
- Los 3 alias de NVIDIA NIM comparten ~40 RPM por clave.
- Para Cohere en `openai-completions`, el único `compat` válido es `maxTokensField: max_tokens`. `supportsStrictTools` y `supportsStrictMode` pertenecen a `anthropic-messages` y provocan error `INVALID_CONFIG`.
- El endpoint `/compatibility/v1` de Cohere no soporta tool-calling estricto fiable en DSH; produce `all generated tool calls were hallucinated`.

---

## 4. DeepSeek Harness (DSH): Versiones, Perfiles y Migración

### Entorno Node y binario
- DSH `0.3.0-rc.4` exige **Node >= 24.22.3**.
- Conflicto común: `~/.local/bin/node` (v22) y `~/.npm-global/bin/dsh` (0.2.2-rc.5) tenían prioridad sobre `nvm`.
- **Solución:** asegurar que `nvm` cargue al final de `~/.bashrc` (o priorizar su `bin` en `PATH`), ejecutar `nvm use 24`, y eliminar el binario antiguo `rm -f ~/.npm-global/bin/dsh`. Verificar:
  - `which node` -> `~/.nvm/versions/node/v24.24.0/bin/node`
  - `dsh --version` -> `0.3.0-rc.4`
- Lanzar siempre el perfil personalizado sin el subcomando `web`:
  - Correcto: `dsh --profile web-0.3-test`
  - Incorrecto: `dsh --profile web-0.3-test web` (`too many arguments`).

### Aislamiento de perfiles y conflicto de parches
- **Regla de oro:** `llm-pi-ai` y `agent-default-model` que se editan desde la UI de un perfil deben vivir en `~/.dsh/profiles/<perfil>/cordis.patch.yml`, **no** en `~/.dsh/cordis.patch.yml` (home). Si están en home, la UI falla con: `Configuration for "llm-pi-ai" is overridden by a home patch or command-line overlay`.
- En DSH `0.3.0`, la clave `agents: []` (incluso vacía) fue eliminada y provoca fallo de carga; debe borrarse de los parches.
- Migración automatizable: `~/.dsh/scripts/migrate_dsh_llm_pi_ai.py` (escribe primero en `profiles/web` y `profiles/headless`, valida, y solo al final quita `llm-pi-ai` de home para no dejar la sesión activa sin adapter `NO_ADAPTER`).

### Gestión de plugins en DSH 0.3.x
- `dsh plugin --profile <p> add <paquete>` puede requerir `pnpm approve` y añadir `allowBuilds` en `pnpm-workspace.yaml` para scripts nativos (`node-pty`, `cloudflared`, `cpu-features`, `ssh2`).
- **Verificar siempre peerDependencies antes de instalar:**
  - `@lovedolove/dsh-codebase-memory-mcp@0.1.10` y `@yukari316/dsh-toolcall-compat@0.1.4` son **incompatibles** con `0.3.0-rc.4`; no forzar con `allow-version`.
  - `dsh-llm-context-guard` instalado en versión incorrecta dejó `ERR_MODULE_NOT_FOUND` (`patcher.mjs`); eliminarlo con `dsh plugin --profile ... remove`.
- **Orquestador nativo compatible:** `@aiwayds/dsh-orchestrator@1.8.1` (requiere `>=0.3.0-rc.1 <0.4.0`).

---

## 5. Orquestación en DSH: Plugin Nativo vs Script Externo

### Patrón general (no reinventar la rueda)
El ciclo **Brief -> Planner -> Tasks atómicas con allowlist -> Executor -> Verify -> Commit** está ampliamente implementado (Ralph loop, Bernstein, loopd, bmad-loop, @aiwayds/dsh-orchestrator, @sshirkit/dsh-orchestrator).
Valor diferencial del stack local: **coste $0 / free tier vía LiteLLM**, simplicidad auditable y separación de gates pesados fuera del turno del LLM.

### A. Plugin nativo `@aiwayds/dsh-orchestrator` (UI)
- Requisitos:
  1. `Enable Orchestrator` marcado en `Orchestrator -> Loop`.
  2. **Planner y Executor deben ser distintos** en `provider + model + effort`. Si son iguales, la UI no guarda (`Some fields are invalid`) o no arranca el bucle.
  3. Cambios en UI aplican al instante; cambios manuales en `cordis.patch.yml` requieren reiniciar `dsh`.
- **Combinación recomendada para trabajo en repos con mucho `AGENTS.md` (ej. `freelancemexico`):**
  - Planner: `Kimi K3 Pro (NIM)` o `Nemotron Super VL (NIM)` (NO Cohere para edición).
  - Executor: `Nemotron Lightning (NIM)` (131K ctx, tool-calling estable).
  - Evitar `Qwen3 8B local` como Executor (8K ctx -> colapso de presupuesto).
  - Evitar `Kimi K3 Pro` como Executor si el stream de tool_calls se silencia >300 s en NIM.
- Límites recomendados: `Progress review every N steps: 0`, `Return to planner after N failures: 2`, `Maximum plan send-backs: 2`, `Parallel execution: OFF`.
- `Decision style`: `Let the agent decide (never ask)` para evitar modales en otros idiomas o bloqueos por aprobación.

### B. Script externo determinista (`orchestrate-feature.py`)
Ubicación: `~/.dsh/scripts/orchestrate-feature.py`, `~/.dsh/prompts/planner.md`, `~/.dsh/prompts/task.md`, `~/.dsh/orchestrator-config.yaml`.
- Flujo:
  1. Lee brief.
  2. Llama al planner vía LiteLLM (`/chat/completions`) pidiendo JSON estricto con `files` (allowlist), `verify_cmd`, `commit_msg`.
  3. Ejecuta cada tarea con `timeout <N>s dsh --profile headless "<prompt>"`.
  4. Comprueba `git status --porcelain`: si aparecen archivos fuera de la allowlist (`stray_files`), aborta sin commitear.
  5. Limpia `*:Zone.Identifier`, ejecuta `verify_cmd` (si falla -> aborta), y hace `git commit` local atómico.
- **Lecciones críticas del script:**
  - Los modelos con *reasoning* (Nemotron Lightning) pueden agotar `max_tokens=1500` en `reasoning_content` y devolver `content: None`. Para planner usar `qwen3-agent-no-think` o subir `max_tokens` a 8192; proteger `strip_json` contra `None`.
  - `verify_cmd` **debe salir con código != 0 si falla**; prohibido usar `|| echo` o `|| true` que oculten el código de salida. Prohibido inventar variables como `$date` dentro de `grep`.
  - `--allow-dirty` solo para `--dry-run`; en ejecución real el repo debe estar limpio o `stray_files` abortará.
  - Los gates pesados (Docker/Playwright/PageSpeed) se ejecutan **después** de commits locales y **antes** de push, nunca mezclados en el mismo turno de edición del LLM.

---

## 6. Codebase Memory MCP y el Bucle del Watcher de Git

- Binario: `/home/merolhack/.local/bin/codebase-memory-mcp` (v0.9.0).
- En DSH 0.2.x se usó `@lovedolove/dsh-codebase-memory-mcp`; en 0.3.0 ese plugin no es compatible y debe usarse el `mcp-manager` nativo o mantener 0.2.x para ese perfil.
- **Bucle infinito `watcher.changed` / `watcher.reindex`:**
  - El watcher usa `strategy=git`; si `git status --porcelain` tiene archivos sucios, reindexa una y otra vez.
  - **Regla obligatoria:** dejar el repo limpio (`git add/commit` o `git stash`) antes de arrancar `dsh web` o la UI de Codebase Memory.
  - Ignorar en `.gitignore` carpetas ruidosas generadas por tests (`reports/2026-*/`, `tests/e2e/playwright-report/`).
- **Puerto `9749` ocupado (`ui.unavailable port=9749 reason=in_use`):**
  - Ocurre si quedó vivo un proceso `codebase-memory-mcp --ui=true --port=9749` de una ejecución anterior.
  - Solución: `pkill -f "codebase-memory-mcp.*--ui=true"` o el wrapper `start-dsh-clean.sh` antes de `dsh web`. El servidor MCP por `stdio` no se ve afectado.

---

## 7. Antigravity IDE, SDK y Puente de Autenticación

- **Antigravity IDE de escritorio:** no acepta `baseURL` personalizada en su modo nativo; usa Gemini nativo + MCPs configurados en `~/.gemini/antigravity/mcp_config.json`.
- **MCPs activos/revisados en IDE:**
  - `ollama-local`: usar ruta absoluta a `Python312\python.exe` (no `"command": "python"`), `MAX_NON_OFFLINE_PROMPT_BYTES=8192`, default `offline_only=True` (para evitar `[ROUTE_TO_GROQ]` en prompts legítimos). En Windows el Modelfile de `qwen3:8b-agent` quedó en 8192 para no dar OOM.
  - `codebase-memory`: invocar desde Windows con `wsl.exe -d Ubuntu-20.04 -- /home/merolhack/.local/bin/codebase-memory-mcp`.
  - `ai-router`, `nvidia-nim`, `groq-cloud`, `litellm` (deshabilitado), `wordpress`, etc.
- **SDK `google-antigravity`:**
  - `LocalOpenAIAgentConfig` ignora `api_key`/headers personalizados.
  - Solución: puente local `scripts/litellm_auth_bridge.py` (`127.0.0.1:4001 -> 127.0.0.1:4000`) que añade `Authorization: Bearer <LITELLM_MASTER_KEY>`.
  - Validado E2E con `test_antigravity_litellm.py` contra NIM y Ollama local (cuando `num_ctx` quedó en 4096/8192).

---

## 8. Imagen y Video: Qué Funciona y Qué No

- **Ollama en Windows:** NO sirve para generar imagen/video (`x/flux2-klein` falla por requerir MLX; `qwen3-vl` solo analiza). No perder tiempo reintentando.
- **Pollinations (`image.pollinations.ai`):** **OK gratuito sin clave** (`HTTP 200`, JPEG ~20 KB, 1.43 s). Proveedor remoto principal de imagen.
- **Hugging Face Inference (`hf-inference`):** retirado (`HTTP 410 deprecated`). `router.huggingface.co/v1/images/generations` da `404`. Descartado.
- **Together AI:** requiere tarjeta/$5 mínimo -> omitido.
- **Gemini Nano Banana Pro (`gemini-3-pro-image`):** `HTTP 200` pagado (2.6 MB, 11.43 s), útil solo si se asume coste.
- **Video API (`gemini-omni-1.1-flash`):** `HTTP 400` por `:generateContent`; requiere Interactions API (fuera del probe actual).
- **Video local en RTX 4060 8GB:** posible vía `stable-diffusion.cpp` + Z-Image Turbo GGUF (~4 GB) o WanGP con Wan2.2 1.3B cuantizado; no cableado al bench todavía.

---

## 9. Benchmarks Realizados y Conclusiones

- **Agentes de código (`component-test`, n=10, `opencode` vs `dsh`, `cbm=off`, `nemotron-lightning-nvidia`):**
  - Paridad funcional: `9/10` passed en ambos.
  - `dsh` consumió **3.3x menos input nuevo** de forma estadísticamente significativa (`p Holm = 0.0090`, `Cliff delta = +0.80`).
  - Tiempo y peticiones favorecieron a `dsh` en medianas, pero sin significancia por 2 outliers de `dsh` (posible latencia/reintentos NIM).
  - Conclusión: una sola tarea no generaliza; usar `dsh` como ejecutor principal en tareas de código por eficiencia de tokens.
- **Media endpoints probe:** Pollinations principal; HF descartado; Gemini pagado anotado; video nativo pendiente.
- **DSH Orchestrator:** validado ciclo Planner -> Executor -> Review en `agent-orchestration-bench`, pero **la validación de diff real es obligatoria** (el contador `Tasks 0/5` y el mensaje "Orchestration completed" pueden no reflejar corrupción de archivos).

---

## 10. Lecciones Aprendidas (Errores y Soluciones)

| Error / Síntoma | Causa raíz | Solución aplicada |
| :--- | :--- | :--- |
| `Output token limit reached` | `max_tokens efectivo = min(declarado, cap_proveedor, contextWindow - prompt - 4096)`; si es negativo se clamp a 1 | Usar modelos de 131K/436K en repos grandes; no usar 8K como Executor; subir `maxTokens` a 16384 en NIM/Cohere |
| `no adapter registered for provider "litellm"` (`NO_ADAPTER`) | Se quitó `llm-pi-ai` de home antes de copiarlo al perfil web activo | Migrar con `migrate_dsh_llm_pi_ai.py`: escribir primero en `profiles/web` y `headless`, validar, y al final retirar de home |
| `Configuration for "llm-pi-ai" is overridden by a home patch` | `llm-pi-ai` definido en `~/.dsh/cordis.patch.yml` (home) pisa al perfil `web` | Mantener `llm-pi-ai` solo en `profiles/<perfil>/cordis.patch.yml`; `agent-default-model` puede quedar en home |
| `too many arguments. Expected 0 arguments but got 1: web` | Usar `dsh --profile custom web` | Para perfil custom usar `dsh --profile web-0.3-test` sin subcomando |
| `summary is not smaller than the shadowed content` (bucle de compactación) | Bloque `compaction` con umbral agresivo o historial muy fragmentado | Eliminar bloque `compaction` manual del perfil; abrir **New Session** |
| `incompatible with dsh 0.2.2-rc.5` al instalar plugins | `dsh` seguía apuntando a `~/.npm-global/bin/dsh` y Node 22 | `nvm use 24`, eliminar `~/.npm-global/bin/dsh`, reinstalar DSH 0.3.0-rc.4 con `--allow-scripts` |
| `all generated tool calls were hallucinated` | Cohere `/compatibility/v1` no cumple tool-calling estricto OpenAI | No usar Cohere como Executor en edición; usar NIM (`Nemotron Lightning` / `Kimi K3 Pro`) |
| `INVALID_CONFIG` por `supportsStrictTools` en Cohere | `supportsStrictTools` no pertenece a `openai-completions` | Dejar en `compat` solo `maxTokensField: max_tokens` (o eliminarlo) |
| Commit corrupto con `<co>...</co: 4:[0]>` en `README.md` | Cohere inyecta etiquetas de citación en el contenido leído/escrito | Descartar commit corrupto (`git reset --hard HEAD~1`); no usar Cohere como Planner/Executor de edición |
| `dsh-llm-context-guard ... patcher.mjs not found` | Paquete instalado bajo 0.2.x/incompleto en 0.3.0 | `dsh plugin --profile <p> remove dsh-llm-context-guard` |
| `pi-ai stream idle timeout after 300000ms` | Kimi K3 Pro en NIM tarda >5 min y bufferea `tool_calls` | Subir `streamIdleTimeoutMs: 1200000`; si cambia a `terminated`, plugin `dsh-undici-timeout-fix`; o cambiar de modelo |
| Bucle `watcher.changed` / `watcher.reindex` | Repo sucio (`git status` no vacío) con `strategy=git` | Dejar el repo limpio (`commit`/`stash`) antes de `dsh web`; ignorar `reports/2026-*/` |
| `ui.unavailable port=9749 reason=in_use` | Proceso viejo `codebase-memory-mcp --ui=true` vivo | `pkill -f "codebase-memory-mcp.*--ui=true"` o usar `start-dsh-clean.sh` |
| `client_secret_*.json` dentro del repo | Archivos OAuth dejados en `wiki/raw` / `wiki/sources` | Mover fuera del repo a `Documents/Freelances/google_secrets/`; ignorar `wiki/raw/*client_secret*.json` |
| `ERROR_NETNAME_DELETED` en Docker Desktop | `wsl --shutdown` con Docker abierto | Cerrar Docker Desktop primero; deshabilitar Kubernetes; probar `networkingMode=NAT` si `mirrored` falla |
| `cudaMalloc failed: out of memory` en Ollama | `num_ctx 16384` + overhead WDDM supera 8 GB | Fijar `PARAMETER num_ctx 8192` en Modelfile (6.2 GB, 100% GPU) |

---

## 11. Mejores Prácticas Operativas y Reglas Anti-Bucle

### Reglas de Oro (Anti-Bucle / Anti-Hang)
1. **Máximo 2 intentos por comando**; si falla dos veces, registrar bloqueo y cambiar de enfoque.
2. **Límite de 15–25 llamadas a herramientas** por tarea; si no termina, entregar avance parcial.
3. **WSL nativo:** nunca ejecutar `wsl -d ...`, `powershell.exe` directo ni `cmd.exe` dentro de WSL; si se requiere Windows, usar wrappers `~/bin/win-ps`, `~/bin/win-ps-file`, `~/bin/win-svc`.
4. **Prohibido imprimir `.env` o claves**; validar existencia con `grep -c '^KEY=.'` sin mostrar valores.
5. **Repos limpios antes de agente/watcher:** `git status --porcelain` vacío (o stash) evita reindexados infinitos y `stray_files`.
6. **Cero secretos en VCS:** `.env`, `logs/`, `work/`, `*client_secret*.json` fuera de Git; rotar cualquier clave expuesta accidentalmente en prompts.
7. **Cero `*:Zone.Identifier`:** limpiar antes de commitear (`find . -not -path './.git/*' -name '*:Zone.Identifier' -delete`).
8. **Cero LaTeX / MathJax:** usar Unicode (`->`, `<=`, `>=`, `!=`, `x`) en documentación y bitácoras.

### Skill global `~/.agents/skills/anti-loop/SKILL.md`
- Frontmatter estricto (`name`, `description`); las 8 reglas base + regla WSL (no `wsl -d`) + regla Codebase Memory (usar MCP `cbm_*` primero) + regla de no buscar `.env` en workspace.

### Wrapper de arranque limpio `~/.dsh/scripts/start-dsh-clean.sh`
1. Mata proceso viejo en `:9749` si existe (`lsof -t -i :9749`).
2. Comprueba `http://127.0.0.1:4000/health/liveliness` hasta 5 veces (2 s); si no es `200`, sale con `exit 1`.
3. Advierte si `git status --short` en el repo tiene cambios sucios.
4. Lanza `exec dsh web "$@"`.

### Separación de responsabilidades
- **LLM / Agente (DSH):** edición atómica, exploración acotada, `verify_cmd` rápido, commit local.
- **Script orquestador (`orchestrate-feature.py`):** plantillas, allowlist `files`, verificación de `stray_files`, rollback lógico (no commit si falla), reporte JSONL.
- **Humano / Antigravity / Windows:** reiniciar `LiteLLM-Proxy` u `Ollama-Serve` tras cambiar `config.yaml`/`.env`, aprobar gates pesados (`Docker/Playwright/PageSpeed`), decidir `git push`.

### Estándares de Wiki (Karpathy + Google OKF)
- `wiki/raw/` inmutable; páginas modulares <= 150–200 líneas con frontmatter OKF (`type`, `title`, `description`, `tags`, `timestamp`, `sources`, `related`).
- `wiki/index.md` catálogo maestro; `wiki/log.md` append-only; enlaces relativos bidireccionales.
- Reindexar `codebase-memory` tras cambios de código (sin gastar cuota LLM con CLI directo).

---

## 12. Runbooks: Arranque Limpio y Comandos de Referencia

### Arranque diario en WSL
```bash
# 1) Verificar Node/DSH correctos
nvm use 24
which node && node -v        # v24.x
which dsh  && dsh --version  # 0.3.0-rc.4

# 2) Arrancar perfil de prueba o estable
cd ~/fl/agent-orchestration-bench
~/.dsh/scripts/start-dsh-clean.sh
# o manual:
# dsh --profile web-0.3-test
```

### Verificación de LiteLLM y modelos
```bash
curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:4000/health/liveliness
export LITELLM_MASTER_KEY=$(grep '^LITELLM_MASTER_KEY=' ~/fl/agent-orchestration-bench/.env | cut -d= -f2)
curl -s http://127.0.0.1:4000/v1/models -H "Authorization: Bearer $LITELLM_MASTER_KEY" | python3 -m json.tool
```

### Probar un modelo aislado (prueba de humo)
```bash
curl -s -X POST http://127.0.0.1:4000/v1/chat/completions \
  -H "Authorization: Bearer $LITELLM_MASTER_KEY" \
  -H "Content-Type: application/json" \
  -d '{"model":"nemotron-lightning-nvidia","messages":[{"role":"user","content":"Responde OK"}],"max_tokens":32}'
```

### Limpieza de procesos LiteLLM en Windows (PowerShell)
```powershell
Stop-ScheduledTask -TaskName "LiteLLM-Proxy" -ErrorAction SilentlyContinue
Get-CimInstance Win32_Process |
  Where-Object { $_.CommandLine -match 'litellm\.exe|run-litellm-daemon' } |
  ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
Start-Sleep -Seconds 2
netstat -ano | findstr :4000
Start-ScheduledTask -TaskName "LiteLLM-Proxy"
Start-Sleep -Seconds 5
curl.exe -s -o NUL -w "%{http_code}\n" http://127.0.0.1:4000/health/liveliness
```

### Script externo de orquestación (dry-run y real)
```bash
cd ~/fl/freelancemexico
# Dry-run (solo planner)
~/.dsh/scripts/orchestrate-feature.py \
  --brief "Añadir comentario HTML <!-- orchestrator-test --> al final de README.md" \
  --dry-run --allow-dirty

# Ejecución real (repo debe estar limpio)
~/.dsh/scripts/orchestrate-feature.py \
  --brief "Añadir comentario HTML <!-- orchestrator-test --> al final de README.md" \
  --branch feature/readme-test \
  --auto-approve-plan
```

### Validación obligatoria tras cada ejecución del Orchestrator
```bash
git status --short
git log -2 --oneline
git show --stat HEAD
git show HEAD -- <archivo_modificado>
```
Confirmar que el diff es exactamente el esperado y que no hay etiquetas `<co>` ni archivos fuera del alcance.

### Higiene de secretos y `Zone.Identifier`
```bash
# Mover secretos fuera del repo
mv wiki/raw/client_secret_*.json /mnt/c/Users/lenin/Documents/Freelances/google_secrets/ 2>/dev/null || true

# Asegurar ignores
grep -qxF 'reports/2026-*/' .gitignore || echo 'reports/2026-*/' >> .gitignore
grep -qxF 'wiki/raw/*client_secret*.json' .gitignore || echo 'wiki/raw/*client_secret*.json' >> .gitignore

# Limpiar Zone.Identifier
find . -not -path './.git/*' -name '*:Zone.Identifier' -type f -delete
```

### Rollback seguro de un commit corrupto de prueba
```bash
git checkout HEAD~1 -- <archivo_corrupto>
git diff --cached HEAD~1 -- <archivo_corrupto>   # debe salir vacío
git reset --hard HEAD~1                          # descartar commit de prueba
```

---

*Fin del documento. Mantener actualizado en `wiki/` conforme evolucionen los modelos, límites gratuitos y versiones de DSH.*
