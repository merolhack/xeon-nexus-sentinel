# XEON-NEXUS-SENTINEL-LLM-WIKI-MASTER.md — Compendio Maestro de Conocimiento Xeon-Nexus-Sentinel
- **Notebook URL:** https://notebook.google.com/notebook/1bd607be-628c-4228-a1f5-5b4f5dd59093
- **Arquitectura:** Google OKF v0.2 + Karpathy 3-Layer LLM Wiki (`wiki/`, `wiki/raw/`, `SPEC.md`)
- **Archivos Compilados:** 69
- **SHA-256:** `1035b5bfc8236eb34535660c9926dcbca525fa87382a239acd69cd9ee336ecb7`
- **Fecha de Compilación:** 2026-12-21T03:53:57.200Z


================================================================================
# FILE: AGENTS.md
================================================================================

# AGENTS.md — Manual Operativo y Directivas de Ingeniería para Agentes de IA

Este documento establece las **reglas estrictas y de cumplimiento obligatorio** para cualquier agente de Inteligencia Artificial (Antigravity IDE, Gemini CLI, Claude, subagentes) o desarrollador que interactúe, genere o modifique código en el repositorio `merolhack/xeon-nexus-sentinel`.

---

## 1. Reglas Estrictas y Mandatos Inmutables

> [!IMPORTANT]
> **MANDATOS OBLIGATORIOS (PRIORIDAD CRÍTICA):**
>
> 1. **Gobernanza MCP y Enrutamiento de Inferencia Secundaria (`ai-router` → `groq-cloud` / `nvidia-nim` / `ollama-local`):**
>    - Punto de entrada único para delegación mecánica o secundaria: **`ai-router` → `delegar_ia(prompt, task_type, sensitive)`** (o el MCP directo correspondiente según sensibilidad y tarea):
>      * **Sin secretos (copy, docs, wiki, resúmenes, diffs, boilerplate):** **`groq-cloud`** (`openai/gpt-oss-120b`, o `openai/gpt-oss-20b` para formato simple), con fallback único **`nvidia-nim`** (`nvidia/nemotron-3.5-lightning-30b-a3b`).
>      * **Arquitectura, priorización P0–P3, contexto largo y visión:** **`nvidia-nim`** (`nvidia/nemotron-3.5-lightning-30b-a3b`, `moonshotai/kimi-k3.1-pro` 1M contexto, o `nvidia/nemotron-3.5-super-vl-120b` para visión multimodal 0 MB VRAM local).
>      * **Secretos (`.env`, tokens, llaves SSH, PII/fiscal) u offline (≤ 1.5 KB):** **`ollama-local`** (`consultar_modelo_local`) con el modelo local **`qwen3:8b-agent`** vía `/api/chat` (`think: false`, `offline_only=True`, **fail-closed** sin fallback a nube). Queda estrictamente prohibido invocar comandos interactivos en consola (`ollama run`) que bloqueen la terminal.
>
> 2. **Siempre leer y actualizar la LLM Wiki como memoria del proyecto:**
>    - Antes de analizar o modificar cualquier componente, el agente DEBE leer `wiki/index.md` y los artículos relevantes en `wiki/` (`systems/`, `concepts/`, `entities/`).
>    - Al concluir cada tarea o sesión de trabajo, es OBLIGATORIO registrar los cambios en `wiki/log.md` y actualizar la página temática de `wiki/` correspondiente para evitar regresiones y pérdida de contexto.
>
> 3. **Siempre eliminar archivos `Zone.Identifier`:**
>    - El entorno híbrido Windows 11 + WSL genera artefactos NTFS de seguridad (archivos `*:Zone.Identifier` o `*Zone.Identifier*`).
>    - El agente DEBE ejecutar rutinariamente la limpieza preventiva con `python3 scripts/clean_ntfs_zones.py` (`npm run ops:clean-ntfs` o `npm run clean:zones`, evitando comandos `find` inline con quoting complejo) antes de crear commits, ejecutar tests o indexar el repositorio.
>    - Ningún archivo `Zone.Identifier` debe ingresar al árbol de control de versiones de Git.
>
> 4. **Siempre usar y mantener Codebase Memory (Auto-Indexación Obligatoria y Rutas POSIX):**
>    - Este proyecto utiliza `codebase-memory` para mantener un grafo de conocimiento semántico (LSP, rutas, funciones y llamadas).
>    - Usar prioritariamente las herramientas MCP del grafo (`search_graph`, `trace_path`, `get_code_snippet`, `query_graph`, `index_status`) antes de recurrir a búsquedas textuales ciegas (`grep`/`find`).
>    - **Regla estricta de rutas POSIX en WSL:** El servidor MCP `codebase-memory` se ejecuta dentro de **WSL (Linux)**. Por lo tanto, **SIEMPRE** debe invocarse con ruta **POSIX** (`repo_path: "/home/merolhack/fl/xeon-nexus-sentinel"`) y nombre canónico de proyecto (`project: "home-merolhack-fl-xeon-nexus-sentinel"`), verificable vía `list_projects`. Queda **PROHIBIDO** pasar rutas UNC de Windows (`\\wsl.localhost\ubuntu-20.04\...`) a `index_repository`, ya que provocan `Indexing worker crashed on a file` (`exit_nonzero`).
>    - **Regla estricta de indexación:** El agente DEBE verificar el estado de indexación (`list_projects` / `index_status`). **Si el proyecto no está indexado, se DEBE ejecutar inmediatamente `index_repository`.** Asimismo, tras añadir, renombrar o refactorizar archivos de código o servicios, es OBLIGATORIO refrescar el grafo con `index_repository`.
>
> 5. **Siempre actualizar Gemini Notebook y solicitar confirmación de actualización:**
>    - El cuaderno oficial de Gemini Notebook para este proyecto es:
>      `https://notebook.google.com/notebook/1bd607be-628c-4228-a1f5-5b4f5dd59093` (ID de biblioteca: `xeon-nexus-sentinel`).
>    - Tras cualquier modificación en la wiki, arquitectura o código clave, el agente DEBE sincronizar el compendio maestro con Gemini Notebook ejecutando `npm run wiki:sync-notebook` o utilizando las herramientas MCP de `notebooklm-mcp` (`add_source`).
>    - Si `notebooklm-mcp` reporta `authenticated: false`, el agente DEBE invocar directamente la herramienta MCP `notebooklm-mcp:setup_auth` (prohibido ejecutar `--setup-auth` vía `run_command`, ya que no muestra la ventana gráfica al usuario).
>    - Tras sincronizar, presentar el resumen de los cambios subidos (archivos, caracteres, SHA-256) y **NO** pedir al usuario que confirme visualmente la fuente en Gemini Notebook (el usuario no siempre puede verificarla). En su lugar, proponer los **próximos pasos** y qué **pruebas BDD** ejecutar para comprobar que todo funciona correctamente.
>
> 6. **Prevención de Bloqueos por Timeout (Anti-Hang y Timeouts Estrictos):**
>    - Queda terminantemente prohibido ejecutar comandos de red, pruebas de conectividad o descargas (`curl`, `Invoke-WebRequest`, sockets, escaneos de puertos) sin un timeout explícito y corto (máximo 5 a 10 segundos, ej: `curl --max-time 10`, `-TimeoutSec 5`).
>    - Prohibido enviar comandos de sondeo simple o verificación ligera a tareas en segundo plano sin guardia de tiempo; procesos colgados sin timeout congelan la sesión del agente por decenas de minutos.
>    - Toda verificación de red debe ejecutarse de forma acotada y si un endpoint no responde en 5 segundos, abortar de inmediato y continuar el flujo sin bloquear al usuario.
>
> 7. **Control de Historial y Fases (1 Fase por Conversación):**
>    - Ejecutar **1 sola fase por conversación** (no mezclar auditoría, Docker, OAuth, CI/CD y wiki en un mismo hilo extenso).
>    - Al cerrar o cambiar de fase, generar un resumen handoff ≤ 2 KB y usar `/compact` o abrir una conversación nueva.
>
> 8. **Regla PowerShell 5.1 → WSL (Anti-Quoting):**
>    - Prohibido pasar comillas dobles anidadas o pipes `|` inline dentro de `wsl.exe -- bash -c`.
>    - Usar siempre scripts `.py` o `.sh` dedicados ejecutados directamente (`wsl.exe -- python3 scripts/...`) y, en comandos con riesgo de bloqueo, envolver con `timeout <N>s ... < /dev/null`.

---

## 2. Prohibición Terminante de Sintaxis LaTeX / MathJax

> [!CAUTION]
> **CERO LATEX / MATHJAX EN CHAT, DOCUMENTOS, CÓDIGO Y WIKI:**
> Antigravity IDE, NotebookLM, GitHub y los terminales CLI no renderizan comandos TeX/LaTeX y muestran el texto fragmentado y roto.
> - **PROHIBIDO:** Usar `$...$`, `$$...$$`, `\( ... \)`, `\[ ... \]` o comandos de barra invertida (`\rightarrow`, `\le`, `\ge`, `\times`, `\pm`, `\frac`, `\text{...}`).
> - **OBLIGATORIO:** Usar exclusivamente caracteres legibles Unicode (`→`, `←`, `≤`, `≥`, `×`, `±`, `≠`, `≈`), ASCII estándar (`->`, `<=`, `>=`, `*`, `!=`) o emojis semánticos (`✅`, `⚠️`, `❌`, `📌`, `🚀`).

---

## 3. Arquitectura del Repositorio y Matriz de Componentes

| Directorio | Propósito | Tecnologías Clave |
| :--- | :--- | :--- |
| `wiki/` | Memoria viva del proyecto según estándar Google OKF v0.2 | Markdown estructurado, Frontmatter YAML |
| `wiki/raw/` | Documentación inmutable de especificaciones y límites | Fichas técnicas de hardware y cuotas Cloud |
| `server/` | Daemon de telemetría y scripts de gobernanza para AlmaLinux 9 | Python 3, Systemd, NUMA, XMRig HTTP API, Ollama |
| `cloud-relay/` | Microservicio REST público para nubes SaaS gratuitas | Python 3.12, FastAPI, Uvicorn, JWT, Docker |
| `ollama-agent/` | Agente local de inferencia, accesible solo por Tailscale Serve | Python, FastAPI, autenticación por nodo, allowlist Ollama, SSE |
| `dashboard/` | Frontend estático publicado en GitHub Pages | Next.js 14+ (SSG), Tailwind CSS, TypeScript, Web Crypto |
| `scripts/` | Automatizaciones de mantenimiento, limpieza y sincronización | Node.js ESM, Bash, MCP Stdio Client |

---

## 4. Política de Cero Secretos en el Repositorio (Zero Secrets in VCS)

1. **Nunca realizar commit de credenciales reales:** No incluir contraseñas en claro, tokens de servidor (`X-Server-Token`), secretos JWT, claves SSH privadas ni API keys en ningún archivo rastreado por Git.
2. **Uso de Variables de Entorno:**
   - En el Cloud Relay: `ADMIN_USER`, `ADMIN_PASSWORD_HASH`, `JWT_SECRET_KEY`, `SERVER_INGEST_TOKEN`.
   - En el Servidor AlmaLinux: `server/daemon/config.yaml` debe utilizar rutas protegidas (`chmod 600`) o variables de entorno del sistema.
   - En GitHub Actions: Configurar secretos en el repositorio (`Settings → Secrets and variables → Actions`).

---

## 5. Protocolo de Ejecución de Tareas en Antigravity IDE

```text
[Inicio de Tarea]
       │
       ▼
1. Consultar LLM Wiki (wiki/index.md y wiki/) + Codebase Memory (si no indexado: index_repository; luego search_graph)
       │
       ▼
2. Delegar tareas secundarias vía `ai-router` → `delegar_ia(prompt, task_type, sensitive)` (`groq-cloud` / `nvidia-nim` / `ollama-local` `qwen3:8b-agent` ≤ 1.5 KB)
       │
       ▼
3. Limpieza preventiva: `python3 scripts/clean_ntfs_zones.py` (`npm run ops:clean-ntfs`)
       │
       ▼
4. Desarrollar/Refactorizar con tipado estricto y sin sintaxis LaTeX
       │
       ▼
5. Ejecutar validaciones y pruebas locales (Next.js export, Python syntax, `ops:ledger`)
       │
       ▼
6. Actualizar documentación viva: wiki/, wiki/log.md y wiki/index.md
       │
       ▼
7. Actualizar Codebase Memory (index_repository)
       │
       ▼
8. Sincronizar con Gemini Notebook (scripts/sync-wiki-to-notebook.mjs)
       │
       ▼
9. Reportar resumen de sincronización, proponer próximos pasos y pruebas BDD (NO pedir confirmación visual de NotebookLM) y verificar GitHub Actions
```


================================================================================
# FILE: SPEC.md
================================================================================

# SPEC.md — Especificación de Memoria Google OKF v0.2 + LLM Wiki

## 1. Visión General

Este repositorio implementa el estándar **Google Open Knowledge Format (OKF v0.2)** combinado con el patrón de diseño **Karpathy LLM Wiki**. Su objetivo es proporcionar una memoria estructurada, determinista y navegable para modelos de lenguaje y agentes de IA, eliminando la necesidad de RAG probabilístico en favor de conocimiento precompilado y enlaces explícitos.

## 2. Taxonomía de Documentos

Toda la base de conocimiento en `wiki/` se clasifica en los siguientes tipos formales:

| Tipo | Directorio | Descripción | Mutabilidad |
| :--- | :--- | :--- | :--- |
| `raw` | `wiki/raw/` | Documentos fuente inmutables, manuales de fabricante y especificaciones técnicas | Solo lectura (Inmutable) |
| `system` | `wiki/systems/` | Componentes de software y servicios ejecutables del ecosistema | Versionado continuo |
| `concept` | `wiki/concepts/` | Principios teóricos, decisiones de diseño, algoritmos y protocolos | Versionado continuo |
| `entity` | `wiki/entities/` | Nodos físicos, servidores, dispositivos y recursos computacionales | Versionado continuo |
| `spec` | Raíz (`SPEC.md`) | Metarreglas y esquemas que definen la estructura de la memoria | Estable |

## 3. Esquema de Frontmatter Obligatorio (OKF v0.2)

Cada archivo en `wiki/` DEBE contener un bloque YAML formal de encabezado con los siguientes atributos:

```yaml
---
type: concept | system | entity | spec
title: "Título Descriptivo y Preciso"
description: "Resumen conciso en una o dos oraciones para indexación rápida por el LLM"
tags: [etiqueta-1, etiqueta-2, etiqueta-3]
created: YYYY-MM-DD
updated: YYYY-MM-DD
---
```

## 4. Estructura de Navegación del Grafo

- **`wiki/index.md`**: Punto de entrada canónico del agente. Contiene el mapa de relaciones entre sistemas, conceptos y entidades físicas.
- **`wiki/log.md`**: Bitácora cronológica acumulativa (append-only) que documenta las sesiones de trabajo, decisiones arquitectónicas y cambios de infraestructura.
- **`AGENTS.md`**: Manual de conducta y directivas operacionales del agente.


================================================================================
# FILE: wiki/index.md
================================================================================

# Índice Maestro del Grafo de Conocimiento (LLM Wiki)

Bienvenido a la memoria central de **Xeon-Nexus-Sentinel**. Este índice es la raíz de navegación para agentes de IA y desarrolladores.

---

## 🗺️ Mapa de Navegación del Ecosistema

```text
                           [wiki/index.md]
                               │
       ┌───────────────────────┼───────────────────────┐
       ▼                       ▼                       ▼
  [wiki/systems/]        [wiki/concepts/]        [wiki/entities/]
  - almalinux-daemon     - cpu-inference-tuning  - hp-server-node
  - cloud-relay-api      - randomx-isolation     - windows-laptop-node
  - nextjs-dashboard     - static-client-auth
                               │
                               ▼
                         [wiki/raw/ Documentación Inmutable]
                         - hp-ml150-g6-specs
                         - intel-xeon-lga1366
                         - free-tier-limits
```

---

## 📚 Catálogo de Documentos Compilados

### 1. Sistemas Operacionales (`wiki/systems/`)
* [almalinux-daemon.md](systems/almalinux-daemon.md) — Agente en Python para recolección de telemetría de hardware y estado de procesos.
* [cloud-relay-api.md](systems/cloud-relay-api.md) — Microservicio FastAPI para ingestión de telemetría y emisión de tokens de acceso en nubes gratuitas.
* [remote-admin-android-cloud-relay.md](systems/remote-admin-android-cloud-relay.md) — Viabilidad del Cloud Relay como plano de control y acceso seguro desde Android con VPN, SSH/Cockpit y escritorio remoto.
* [remote-admin-setup-scripts.md](systems/remote-admin-setup-scripts.md) — Enrolamiento Tailscale de Android y setup de Tailscale/OpenSSH restringido para Windows 11 y AlmaLinux 9, con auditorías y pruebas desde Telcel.
* [remote-prompt-dispatch.md](systems/remote-prompt-dispatch.md) — Diseño e implementación del envío autenticado de prompts, orquestación híbrida (Ollama/Groq/NVIDIA) y lectura controlada de proyectos WSL por Tailscale.
* [remote-workspace-jobs-and-docker-testing.md](systems/remote-workspace-jobs-and-docker-testing.md) — Análisis de ejecución remota en Fase 2, estado de Docker Desktop en Windows 11/WSL2 y diseño de Jobs asíncronos con allowlist para pruebas.
* [remote-mcp-over-tailscale.md](systems/remote-mcp-over-tailscale.md) — Diferencia entre MCP stdio y HTTP remoto, publicación privada con Tailscale Serve y configuración para VS Code Copilot.
* [passive-income-bandwidth-sharing.md](systems/passive-income-bandwidth-sharing.md) — Stack PacketStream + EarnApp (Docker), estado operativo y diseño de monitoreo remoto de contenedores y ganancias en el dashboard (README: `passive-income/README.md`).
* [nextjs-dashboard.md](systems/nextjs-dashboard.md) — Frontend estático exportado para GitHub Pages con panel interactivo y gráficos en tiempo real.
* [headless-pxe-netboot.md](systems/headless-pxe-netboot.md) — Servidor PXE/TFTP/HTTP autónomo y pipeline de despliegue desatendido para servidores sin monitor ni teclado.
* [local-autonomous-agent-stack-vixl-litellm.md](systems/local-autonomous-agent-stack-vixl-litellm.md) — Stack de agente autónomo local con Vixl IDE, Aider CLI, LiteLLM Proxy, Ollama y servidores MCP.
* [litellm-opentelemetry-jaeger-observability.md](systems/litellm-opentelemetry-jaeger-observability.md) — Trazado distribuido de LiteLLM con OpenTelemetry (`otlp_http` `:4318`) y Jaeger All-in-One (`:16686`).
* [LiteLLM multi-provider runbook](runbooks/dsh-litellm-multi-provider.md) — Routing config for Ollama, NIM, Groq, optional OpenRouter
* [deepseek-harness-dsh.md](systems/deepseek-harness-dsh.md) — Instalación `@deepseek-ai/dsh@0.3.0-rc.4` en WSL2, aislamiento `web-0.3-test`, composición Cordis, advertencias `allowScripts` y catálogo LiteLLM.
* [dsh-orchestrator-plugin.md](systems/dsh-orchestrator-plugin.md) — Arquitectura planner-executor-review (`@aiwayds/dsh-orchestrator@1.8.1`), sincronización dual de config y riesgos en capas gratuitas.
* [dsh-local-scripts-and-automation.md](systems/dsh-local-scripts-and-automation.md) — Auditoría de `~/.dsh/`: `start-dsh-clean.sh`, `orchestrate-feature.py`, `migrate_dsh_llm_pi_ai.py`, perfiles y discrepancias detectadas.
* [agent-orchestration-bench.md](systems/agent-orchestration-bench.md) — Banco paralelo: LiteLLM nativo Windows (`custom_callbacks.py`, puente `:4001`), 6 alias, límites gratuitos, Codebase Memory `0.9.0` y resultados empíricos `n=10`.
* [ai-usage-observability-pipeline.md](systems/ai-usage-observability-pipeline.md) — Fase P1: `ai_usage_collector.py`, tabla `llm_usage_hourly`, `/api/ai/usage` + `/api/ai/summary` y panel `AiUsagePanel.tsx`.
* [ollama-agent-litellm-cbm-bridge.md](systems/ollama-agent-litellm-cbm-bridge.md) — Fase P2: prefijo `litellm:<alias>` (fail-closed a Ollama) y bridge read-only `/api/cbm/*` para Codebase Memory.
* [dsh-remote-control-plane.md](systems/dsh-remote-control-plane.md) — Fase P3: cola secuencial de 1 worker (`dsh_runner.py`), tabla `agent_runs`, `sync_dsh_runs.py` y panel `AgentRunsPanel.tsx`.
* [local-services-control-panel.md](systems/local-services-control-panel.md) — Fase 2: control allowlisted de servicios WSL2 (`services_ctl.py`, `/api/services/*`) y panel `ServicesControlPanel.tsx`.
* [hybrid-cloud-inference-nvidia-nim.md](systems/hybrid-cloud-inference-nvidia-nim.md) — Topología de inferencia híbrida con NVIDIA NIM, Moonshot Kimi K3 Pro (1M contexto) y LiteLLM Proxy.
* [github-copilot-byok-nvidia-groq.md](systems/github-copilot-byok-nvidia-groq.md) — Diferencia entre el catálogo de Copilot y BYOK de VS Code para enrutar modelos NVIDIA NIM/Groq por LiteLLM; incluye resultados de validación local.
* [gemini-notebook-authentication.md](systems/gemini-notebook-authentication.md) — Autenticación del MCP de NotebookLM y diferencias entre ejecutar la sincronización en Windows y WSL.

### 2. Conceptos y Protocolos de Ingeniería (`wiki/concepts/`)
* [cpu-inference-tuning.md](concepts/cpu-inference-tuning.md) — Optimización de inferencia cuantizada (GGUF Q4_K_M) en arquitecturas Intel Xeon legadas sin AVX2.
* [randomx-cache-isolation.md](concepts/randomx-cache-isolation.md) — Regla de afinidad y memoria caché L3 (2 MB por hilo) para minería RandomX y gobernanza con IA.
* [static-client-auth.md](concepts/static-client-auth.md) — Esquema de autenticación criptográfica en el cliente mediante Web Crypto API y tokens JWT.
* [secrets-management-and-gitguardian.md](concepts/secrets-management-and-gitguardian.md) — Gestión segura de credenciales, política de cero secretos y validación con GitGuardian y pre-commit hooks.
* [storage-optimization-and-gdrive-backup.md](concepts/storage-optimization-and-gdrive-backup.md) — Optimización de disco local (Windows 11 / WSL2) y respaldos seguros en Google Drive con rclone (5 TiB).
* [execution-timeouts-and-anti-hang-patterns.md](concepts/execution-timeouts-and-anti-hang-patterns.md) — Políticas estrictas de timeout y patrones anti-bloqueo en comandos de red y diagnóstico del agente.
* [strata-vs-ollama-inference.md](concepts/strata-vs-ollama-inference.md) — Análisis arquitectónico de Strata Frameworks (MoE Qwen3.8/GLM), jerarquía de memoria y viabilidad frente a Ollama en CPU Xeon Nehalem.
* [server-memory-and-bios-governance.md](concepts/server-memory-and-bios-governance.md) — Gobernanza de memoria DDR3 ECC (RDIMM vs UDIMM), reglas de coexistencia y configuración de arranque en BIOS y Smart Array P410.
* [headless-boot-diagnostics-and-telemetry.md](concepts/headless-boot-diagnostics-and-telemetry.md) — Diagnóstico de arranque sin monitor, telemetría de capa física PHY (100M/1G) y automatización de inicio iPXE (sanboot).
* [local-vlm-hallucinations-and-autonomous-harness-limits.md](concepts/local-vlm-hallucinations-and-autonomous-harness-limits.md) — Límites de modelos VLM locales (8B), riesgos en harnesses autónomos y la paradoja de la verificación humana.
* [dual-mcp-governance-ollama-and-nvidia.md](concepts/dual-mcp-governance-ollama-and-nvidia.md) — Gobernanza dual de inferencia secundaria (Ollama Local vs NVIDIA NIM) y mandato de auto-indexación en Codebase Memory.
* [vixl-agent-no-response-troubleshooting.md](concepts/vixl-agent-no-response-troubleshooting.md) — Diagnóstico de turnos agénticos sin respuesta, tool calls ausentes y fallos de sandbox en Vixl.
* [token-orchestration-and-budget.md](concepts/token-orchestration-and-budget.md) — Matriz de asignación por categoría, bloques de contexto por stack, telemetría JSONL (alerta 20%) y extracción granular `#L<inicio>-L<fin>`.
* [dsh-remote-connection-and-security.md](concepts/dsh-remote-connection-and-security.md) — Diagnóstico de la advertencia loopback (`127.0.0.1:3080`) en `dsh web`, rechazo de wildcards (`--host`) y acceso multi-dispositivo seguro con Tailscale.
* [unified-remote-ai-agent-stack.md](concepts/unified-remote-ai-agent-stack.md) — Arquitectura en 3 planos (Zero Trust) y hoja de ruta P0–P3 para conectar Next.js con `dsh`, Codebase Memory, LiteLLM, Supabase, Render, NVIDIA NIM, Groq y Ollama.
* [remote-service-lifecycle-and-prompt-dispatch.md](concepts/remote-service-lifecycle-and-prompt-dispatch.md) — Matriz de servicios controlables desde Next.js + Tailscale (Windows vs WSL2), 3 vías para enviar prompts a `dsh`/LiteLLM y checklist operativo.
* [ollama-vram-cold-load-timeouts.md](concepts/ollama-vram-cold-load-timeouts.md) — Comportamiento de carga fría en VRAM (RTX 4060 `8 GB`, `qwen3:8b-8k` `6.18 GB`): timeouts iniciales `>25–30 s` vs `83–285 ms` en caliente, diagnóstico y mitigaciones.
* [dsh-litellm-troubleshooting-and-quirks.md](concepts/dsh-litellm-troubleshooting-and-quirks.md) — Matriz consolidada de fallos y soluciones de DSH `0.3.0-rc.4`, LiteLLM Windows, Ollama, NIM, Groq, Cohere, Codebase Memory y Docker/WSL2 (incluye endpoints de media y reglas no aplicables).

### 2.1. Guías y Síntesis (`wiki/guides/`, `wiki/synthesis/`)
* [wiki/guides/README.md](guides/README.md) — Índice de guías operativas paso a paso.
* [tailscale-proliant-enrollment.md](guides/tailscale-proliant-enrollment.md) — Guía reproducible y rollback para enrolar el HP ProLiant ML150 G6 en Tailscale.
* [remote-operations-p0-p2-checklist.md](guides/remote-operations-p0-p2-checklist.md) — Checklist vigente (P0–P2): planos Zero Trust, arranque de `ollama-agent` y `dsh web`, contratos verificados, Fase P2 HP ProLiant y mitigación de riesgos.
* [common-operations-prompts-and-executors.md](guides/common-operations-prompts-and-executors.md) — Matriz multi-stack (WordPress/Node.js/Python) de prompts por ejecutor, compatibilidad de repos en `/home/merolhack/fl/` y benchmark `Planner`/`Executor` en `dsh-orchestrator`.
* [remote-operations-windows11-laptop.md](guides/remote-operations-windows11-laptop.md) — Operación remota en laptop Windows 11: energía CA (`0x00000000`), pausa de Windows Update, scripts PowerShell, prueba móvil 4G/5G y riesgos (luz/internet/calor).
* [wiki/synthesis/README.md](synthesis/README.md) — Índice de síntesis transversales del ecosistema.
* [weekly-telemetry-audit-2026-w49.md](synthesis/weekly-telemetry-audit-2026-w49.md) — Auditoría semanal de telemetría JSONL (2026 W49): consumo por proveedor, latencias y tasa de fallback.
* [telemetry-evolution-and-external-consumers.md](synthesis/telemetry-evolution-and-external-consumers.md) — Indicadores antes/después (colectores, relay, Supabase, dashboard) y contrato de lectura para DeepSeek harness (`dsh`) y otros servicios externos.

### 3. Entidades de Hardware e Infraestructura (`wiki/entities/`)
* [hp-server-node.md](entities/hp-server-node.md) — Servidor empresarial HP ProLiant ML150 G6 en modo headless con AlmaLinux 9 Minimal.
* [windows-laptop-node.md](entities/windows-laptop-node.md) — Estación de trabajo Windows 11 con Antigravity IDE, Ollama y consola de administración remota.

### 4. Especificaciones y Referencias Inmutables (`wiki/raw/`)
* [hp-ml150-g6-specs.md](raw/hardware/hp-ml150-g6-specs.md) — Manual de especificaciones y capacidades del servidor HP ProLiant ML150 G6.
* [intel-xeon-lga1366.md](raw/hardware/intel-xeon-lga1366.md) — Características de arquitectura Nehalem/Westmere (SSE4.2, NUMA triple canal).
* [free-tier-limits.md](raw/cloud/free-tier-limits.md) — Cuotas y límites operativos de Koyeb, Zeabur, Render y GitHub Pages.
* [mystnodes-deployment.md](raw/mystnodes-deployment.md) — Guía de despliegue de nodos MystNodes en Windows 11 y AlmaLinux 9.
* [runbook-operacion-remota-p0-p2-nextjs-ia.md](raw/runbook-operacion-remota-p0-p2-nextjs-ia.md) — *(Histórico)* Runbook original P0–P2; vigente ingerido en [remote-operations-p0-p2-checklist.md](guides/remote-operations-p0-p2-checklist.md).
* [dsh-litellm-ollama-lessons-learned.md](raw/dsh-litellm-ollama-lessons-learned.md) — *(Histórico)* Compendio multi-proyecto DSH/LiteLLM/Ollama/NIM; vigente ingerido en [dsh-litellm-troubleshooting-and-quirks.md](concepts/dsh-litellm-troubleshooting-and-quirks.md).
* [common-operations.md](raw/common-operations.md) — *(Histórico)* Runbook base de 8 operaciones comunes; vigente ingerido en [common-operations-prompts-and-executors.md](guides/common-operations-prompts-and-executors.md).

---

## 🛠️ Bitácora y Operaciones
* [AGENTS.md](../AGENTS.md) — Directivas y reglas estrictas para agentes de IA.
* [SPEC.md](../SPEC.md) — Esquema OKF v0.2 de la memoria de conocimiento.
* [log.md](log.md) — Bitácora de cambios y decisiones técnicas.
- [Guía de Expansión de Hardware, Despliegue de LLMs SSE4.2 y Orquestación Cripto](concepts/hardware-upgrades-and-crypto-orchestration.md)
- [Nodo de Trabajo: Laptop THUNDEROBOT ZERO](entities/thunderobot-laptop-node.md)
- [Arquitectura Híbrida: Laptop RTX 4060 + Servidor HP 24/7](concepts/hybrid-ai-and-crypto-synergy.md)
- [Topología de Red Autónoma: Repetidor AC1200 y Multi-ISP](systems/dual-wan-and-repeater-network-topology.md)
- [Stack de Agente Autónomo Local: Vixl, LiteLLM y Ollama](systems/local-autonomous-agent-stack-vixl-litellm.md)


================================================================================
# FILE: wiki/runbooks/dsh-litellm-multi-provider.md
================================================================================

# LiteLLM Multi-Provider Orchestration Runbook

**Type:** runbook
**Status:** active
**Last reviewed:** 2026-12-15

---

## Overview

This runbook documents the LiteLLM gateway configuration for dsh multi-provider routing.
LiteLLM runs as a gateway at `http://127.0.0.1:4000` and mediates requests to:
- Ollama (local qwen3-agent-no-think, think:false)
- NVIDIA NIM (nemotron-lightning-nvidia, nemotron-super-vl-nvidia, kimi-k3-pro-nvidia)
- Groq (groq-gpt-oss-120b)
- OpenRouter (optional, activated only if OPENROUTER_API_KEY is non-empty)

---

## Gateway Health Checks

| Endpoint | Expected | Notes |
|---|---|---|
| `GET /health/liveliness` | `200` | Must return 200; blocking if non-200 |
| `GET /v1/models` | `200` | Authenticated with `LITELLM_MASTER_KEY`; lists available models |

**Failure action:** Do not continue until `/health/liveliness` returns 200.

---

## Environment Variables

| Variable | Required? | Description |
|---|---|---|
| `LITELLM_MASTER_KEY` | Yes | Master key for LiteLLM proxy authentication |
| `NVIDIA_API_KEY` | Yes | Required for NIM models (nemotron-lightning-nvidia, nemotron-super-vl-nvidia, kimi-k3-pro-nvidia) |
| `GROQ_API_KEY` | Yes | Required for groq-gpt-oss-120b |
| `OPENROUTER_API_KEY` | No | If non-empty, enables OpenRouter-free layer (rpd: 50) |

**Zero secrets:** Only env names may be referenced; never print secret values in logs/commits/outputs.

---

## Model Configuration

| Model ID | Provider | baseURL | think:false | contextWindow |
|---|---|---|---|---|
| `qwen3-agent-no-think` | litellm (Ollama) | `http://127.0.0.1:4000/v1` | Yes | **8192** |
| `kimi-k3-pro-nvidia` | litellm (NIM) | `https://integrate.api.nvidia.com/v1` | N/A | 131072 |
| `nemotron-super-vl-nvidia` | litellm (NIM) | `https://integrate.api.nvidia.com/v1` | N/A | 131072 |
| `nemotron-lightning-nvidia` | litellm (NIM) | `https://integrate.api.nvidia.com/v1` | N/A | 131072 |
| `groq-gpt-oss-120b` | litellm (Groq) | N/A | N/A | 131072 |
| `openrouter-free*` | litellm (OpenRouter) | N/A | N/A | N/A *(if key present)* |

*\*OpenRouter-free: only added to litellm_config.yaml if `OPENROUTER_API_KEY` is non-empty in `.env`. Limits: rpd: 50 (free tier).*

---

## Rate Limits (limits.yaml)

| Alias | rpd | tpd | tpm | Notes |
|---|---|---|---|---|
| `qwen3-agent-no-think` | — | — | — | Local: limited by 8 GB VRAM |
| `groq-gpt-oss-120b` | 1000* | 200000 | 8000 | Free tier; avoid loop testing (429 risk) |
| `openrouter-free` | **50** | — | — | Only if OPENROUTER_API_KEY set |

*\*Possible adjustment to 100 since 2026-12-14 (unconfirmed).*

---

## Routing Logic

1. **dsh profile `web`** uses `agent-default-model` → `litellm` → `nemotron-lightning-nvidia`
2. **Bench runner** reads `BENCH_MODEL` from `.env` (default: `nemotron-lightning-nvidia`)
3. **OpenRouter insertion:** If `OPENROUTER_API_KEY` is non-empty in `.env`, the `openrouter-free` alias is uncommented in `litellm_config.yaml` and the LiteLLM proxy is restarted.
4. **If `OPENROUTER_API_KEY` is empty/absent:** OpenRouter config remains commented out; no change to proxy.

---

## Operational Steps

### 1. Verify Gateway Health

```bash
curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:4000/health/liveliness
# Must return 200
```

### 2. List Available Models

```bash
curl -s "http://127.0.0.1:4000/v1/models" -H "Authorization: Bearer $(grep '^LITELLM_MASTER_KEY=' ~/.env | cut -d= -f2)"
```

### 3. Update cordis.patch.yml (qwen3 contextWindow)

```yaml
- id: qwen3-agent-no-think
  name: Qwen3 8B local
  contextWindow: 8192  # was 16384
```

### 4. Restart LiteLLM Proxy (if OpenRouter config changed)

```bash
# Only if OPENROUTER_API_KEY was added/removed
# Kill and restart the proxy process
```

### 5. Validate dsh Config

```bash
dsh --profile web --dump-config | grep -A 40 'id: llm-pi-ai'
```

### 6. Update wiki/log.md

Append an entry documenting the change (see format below).

### 7. Commit locally (no git push)

```bash
git add wiki/index.md wiki/log.md cordis.patch.yml litellm_config.yaml .env.example limits.yaml
git commit -m "chore(dsh): align qwen contextWindow to 8192 and document LiteLLM multi-provider routing"
# Do NOT git push --force; no branch deletion
```

### 8. Reindex codebase-memory

```bash
# Required after any file changes in agent-orchestration-bench
```

### 9. Clean Zone.Identifier files

```bash
python3 scripts/clean_ntfs_zones.py
```

---

## wiki/index.md Entry

Add a one-line entry under the LLM section:

```markdown
* [LiteLLM multi-provider runbook](wiki/runbooks/dsh-litellm-multi-provider.md) — Routing config for Ollama, NIM, Groq, optional OpenRouter
```

## wiki/log.md Entry (append)

```markdown
### [2026-12-15] LiteLLM multi-provider orchestration alignment

- **Autor / Agente:** lead (root agent)
- **Objetivo:** Alinear qwen3 contextWindow a 8192, documentar enrutamiento multi-provider LiteLLM, actualizar config/cordis.patch.yml y runbook
- **Cambios realizados:**
  - `cordis.patch.yml`: contextWindow qwen3-agent-no-think 16384→8192
  - `wiki/runbooks/dsh-litellm-multi-provider.md`: nuevo runbook ≤150 líneas
  - `wiki/index.md`: agregada entrada al runbook
  - `wiki/log.md`: entrada de decisión añadida
  - Sin cambios en OpenRouter (KEY no configurada)
```

---

## Verification Checklist

- [ ] `/health/liveliness` returns 200
- [ ] `/v1/models` authenticated returns models list
- [ ] `contextWindow` for `qwen3-agent-no-think` is 8192 in cordis.patch.yml
- [ ] OpenRouter config: commented if KEY absent, uncommented if present
- [ ] `limits.yaml` openrouter-free rpd: 50
- [ ] Runbook created at `wiki/runbooks/dsh-litellm-multi-provider.md` ≤150 lines
- [ ] `wiki/index.md` updated with runbook entry
- [ ] `wiki/log.md` appended with decision entry
- [ ] `dsh --profile web --dump-config` valid
- [ ] Local commit on main (no push)
- [ ] codebase-memory reindexed
- [ ] Zone.Identifier cleaned


================================================================================
# FILE: wiki/entities/hp-server-node.md
================================================================================

---
type: entity
title: "Nodo Físico: Servidor HP ProLiant ML150 G6"
description: "Servidor empresarial torre de doble zócalo Xeon operando en modo headless con AlmaLinux 9 Minimal"
tags: [servidor, hp-proliant, almalinux, headless, ilo, xeon, smart-array, ipxe]
created: 2026-11-22
updated: 2026-12-02
---

# Nodo Físico: Servidor HP ProLiant ML150 G6 (`hp-server-node`)

## 1. Identificación y Rol

* **Hostname Local:** `xeon-sentinel.local` o IP estática en red interna.
* **Sistema Operativo Destino:** AlmaLinux 9.x Minimal (x86_64, sin interfaz gráfica). Instalación desatendida completada en arreglo RAID Smart Array P410 (`/dev/sda`).
* **Sistema Operativo Preexistente (Erradicado):** Windows Server 2008 R2 Enterprise (sobrescrito y particionado por Kickstart).
* **Modo Operativo:** Headless continuo (sin teclado ni monitor conectados en producción).
* **Propósito:** Nodo de cómputo en segundo plano para minería RandomX de baja prioridad, ejecución cuantizada de modelos ligeros con `llama.cpp` y recolección de métricas.

## 2. Puntos de Entrada y Control

* **HP iLO 100i (BMC):** Puerto Ethernet dedicado o compartido. Permite control de energía (power-on/reboot forzado) e inspección de salud térmica.
* **OpenSSH (Puerto 22):** Requiere endurecimiento antes de acceso remoto: cuenta no-root, autenticación por clave pública y `PermitRootLogin no`. No almacenar credenciales en esta ficha.
* **Cockpit (Puerto 9090):** Panel web nativo para gestión de discos, red, paquetes y terminal web directa.
* **Daemon Local (xeon-sentinel):** Servicio systemd que recopila telemetría y controla el gobernador de alternancia.

## 3. Especificaciones de Hardware Verificadas en Laboratorio

* **Procesadores:** Dual Intel Xeon LGA1366 (Nehalem, 4 núcleos por zócalo, SSE4.2, triple canal de memoria DDR3 ECC).
* **Memoria RAM Verificada y Población de Slots:**
  * **Configuración Actual Operativa:** 8192 MB (8 GB) limpios en DDR3-1333 Registered ECC.
  * **Módulos Instalados:** 2 × Micron 4 GB `PC3-10600R` (`MT36JBZS51272PY-1G4D1`) en zócalos primarios blancos `DIMM 2A` y `DIMM 4B` de CPU1.
  * **Gobernanza de Memoria y Coexistencia:** Prohibición absoluta de mezcla entre módulos RDIMM y UDIMM (`PC3-10600E`). Los módulos preexistentes heredados (2x Nanya 4GB + 1x Samsung 2GB UDIMM) fueron desacoplados para garantizar la estabilidad eléctrica. (Véase detalle en [server-memory-and-bios-governance.md](../concepts/server-memory-and-bios-governance.md)).
* **Controlador de Almacenamiento:** HP Smart Array P410 con caché SAS/SATA y arreglo RAID activo.
* **Unidades de Disco Físicas (Identificadas en Bahías Hot-Plug):**
  * **Bahía 1:** 450 GB SAS 6G Dual-Port 15,000 RPM (HP Spare: `517352-001`).
  * **Bahía 2:** 450 GB SAS 6G Dual-Port 15,000 RPM (HP Spare: `517352-001`).
  * **Bahía 3:** Vacía.
  * **Bahía 4:** Bandeja ciega de relleno (Drive Blank Filler).
* **Puertos y Panel Frontal:**
  * 2 puertos frontales USB 2.0 (compatibles con teclado/mouse USB).
  * LEDs de estado: LED de encendido (Verde continuo), LED de salud del chasis (Verde continuo, confirmando salud operativa 100%), LED de actividad de red.
  * Botón de encendido frontal (Power/Standby con apagado forzado de 5 segundos).
* **Puertos de Red (NIC):** Dos puertos Gigabit integrados HP NC107i (Broadcom BCM5723):
  * **Puerto 1 / Mgmt (inferior):** Puerto Ethernet primario para PXE Netboot, enlace Gigabit con la laptop (192.168.137.1) y gestión.
  * **Puerto 2 (superior):** Puerto Ethernet secundario.
* **Video y Pantalla:** Chip gráfico Matrox G200 integrado con salida VGA trasera estándar.
* **Unidad Óptica:** Lector interno frontal DVD/CD SATA/IDE con bandeja motorizada (`hp DVDROM DH40N`).

## 4. Hallazgos y Resultados de las Pruebas Físicas (Noviembre 2026)

* **Diagnóstico de Video VGA a HDMI y Pérdida de Sincronismo:**
  * Se conectó un adaptador activo VGA a HDMI hacia una pantalla/TV HDMI LG.
  * El conversor activo requiere alimentación auxiliar de 5V micro-USB para energizar el circuito analógico-digital. Al energizarlo, la pantalla proyecta nítidamente el logo gráfico inicial de HP ProLiant.
  * Durante la transición del logo gráfico (640×480) hacia el modo texto (720×400 / Option ROMs), el puerto VGA reinicia momentáneamente la señal de sincronismo, causando que algunos convertidores pierdan el bloqueo de reloj y la TV muestre *"No hay señal"*.
* **Diagnóstico Acústico de Beeps de POST:**
  * **2 beeps cortos:** Ocurrieron al encender el servidor con las charolas de discos SAS extraídas hacia afuera. La controladora Smart Array P410 detectó la ausencia del arreglo (`1785-Slot X Drive Array - Drive(s) Not Detected`) y detuvo el POST esperando confirmación interactiva (`Press <F1> to continue, <F2> to configure`).
  * **1 beep corto:** Al volver a insertar los discos SAS en sus bahías y encender el servidor, sonó un único beep corto, el cual corresponde al código estándar de éxito de POST y transferencia de control hacia el dispositivo de arranque.
* **Intervención y Validación de Teclado y Setup de BIOS:**
  * Se confirmó la disponibilidad de teclado USB para la interacción directa con el firmware.
  * Tecla de acceso confirmada al BIOS Setup: **`F10`** (o `Supr` / Delete).
  * Firmware detectado: **AMI BIOS v02.61, ROMID 021, Fecha de Revisión 01/18/2011**.
  * Detección de Procesador: Intel(R) Xeon(R) CPU E5504 @ 2.00GHz (1 CPU físico, 4 de 4 cores lógicos habilitados).
  * Detección de Memoria: **`System Memory Size: 8192MB` (8 GB)** limpios y estables tras aislar los dos módulos nuevos VLP Micron/IBM 4 GB DDR3 ECC Registered en las ranuras primarias blancas `DIMM2A` y `DIMM4B`.
  * Dirección MAC integrada: **`44-1E-A1-6E-D2-E4`** (HP NC107i Gigabit / Broadcom MBA v11.0.8).
* **Despliegue y Conclusión Exitosa de AlmaLinux 9 vía Vía B (inst.stage2 Oficial):**
  * La instalación desatendida se ejecutó mediante arquitectura de red en dos fases con `inst.stage2=http://repo.almalinux.org/almalinux/9/BaseOS/x86_64/os` y `inst.ks=http://192.168.137.1:8000/ks.cfg`.
  * Parámetros de pantalla optimizados: `nomodeset inst.text console=tty0 console=ttyS0,115200n8`, erradicando el parámetro obsoleto `vga=normal` que provocaba excepciones de CPU.
  * Se transfirieron más de 1.4 GB de paquetes RPM base a velocidades de entre 23 y 31 MB/s a través del enlace Gigabit de la laptop (`192.168.137.1`).
  * Anaconda completó el particionado de los discos SAS 15K RPM (`/dev/sda`), instaló el cargador GRUB en el MBR, ejecutó la configuración `%post` de SSH y sincronizador `chronyd`, y ejecutó el reinicio autónomo hacia el disco SAS local.
## 5. Telemetría y Estado Operativo en Vivo de AlmaLinux 9 (Noviembre 2026)

Tras el reinicio del servidor y la cesión de control al almacenamiento SAS local, se reportó históricamente acceso SSH administrativo con root en la red local. Ese estado no cumple el requisito de acceso remoto seguro: antes de habilitarlo, configura una cuenta no-root con clave pública y deshabilita el login SSH de root. La telemetría auditada en esa sesión reportó:

* **Sistema Operativo y Kernel:** `AlmaLinux release 9.9 (Chartreuse Bobcat)` con kernel Linux `5.14.0-741.27.1.el9_9.x86_64`.
* **Procesador Físico:** Intel Xeon E5504 @ 2.00 GHz, 4 núcleos físicos (0-3), 1 zócalo poblado, SSE4.2, 4 MB L3 caché, nodo NUMA 0.
* **Memoria RAM Real:** 7.5 GiB utilizables en DDR3 Registered ECC Micron (`PC3-10600R`). Consumo base en reposo de solo 509 MiB (7.0 GiB libres para inferencia y cómputo) y Swap de 7.9 GiB.
* **Almacenamiento SAS Real (`lsblk` / `df -h`):**
  * `/dev/sda1` (1.0 GB XFS): Montado en `/boot`.
  * `/dev/sda2` (7.9 GB SWAP): Partición de intercambio activa.
  * `/dev/sda3` (70.0 GB XFS): Partición raíz `/` (2.1 GB usados, 68 GB disponibles).
  * `/dev/sda5` (340.3 GB XFS): Partición `/home` para datasets y binarios.
* **Red Gigabit e Internet:**
  * Interfaz del SO: `enp4s0` con dirección IPv4 estática `192.168.137.50/24`.
  * Conectividad WAN: Confirmada mediante resolución HTTP/2 hacia `repo.almalinux.org` vía nodo CDN en Querétaro.
* **Sincronización Horaria (NTP):**
  * Servicio `chronyd` activo y sincronizado.
  * Zona horaria: `America/Mexico_City (CST, -0600)`.
  * La hora del RTC y del reloj del sistema ha quedado corregida automáticamente, neutralizando el desfase de fábrica de 2011.
* **Hoja de Ruta de Expansión y Cargas de Trabajo:** Véase [hardware-upgrades-and-crypto-orchestration.md](../concepts/hardware-upgrades-and-crypto-orchestration.md) para detalles sobre actualización a doble socket Xeon 5600, disipador HP `513944-001`, memorias RDIMM, viabilidad de GPU 75W, compilación de `llama.cpp` (SSE4.2) y orquestación DeNet Storage / Cripto.
* **Topología de Red y Autonomía 24/7:** Véase [dual-wan-and-repeater-network-topology.md](../systems/dual-wan-and-repeater-network-topology.md) para detalles del desacoplamiento de la laptop mediante repetidor AC1200, IP aliasing y estrategia multi-proveedor (Megacable Fibra + EniNetworks WISP).

## 6. Estado de enrolamiento (2026-12-02) — BLOQUEADO

- **Estado:** `BLOCKED_PENDING_HARDWARE` (P3.1 pospuesto por servidor apagado).
- **Evidencia de verificación (Windows/WSL):**
  - `tailscale status`: solo `freelance-work` (Windows) y `moto-g17-power` (Android, offline).
  - Pruebas SSH (`timeout 2s`): `192.168.137.50:22` → `SSH UNREACHABLE`; `xeon-sentinel.local:22` → `SSH UNREACHABLE`.
  - Interfaces Windows: `Ethernet` (`192.168.137.1/24`) `Disconnected (0 bps)`; `Ethernet 2` `Up (1 Gbps)` con APIPA `169.254.210.84/16`; `Wi-Fi` (`192.168.1.8/24`) sin MAC `44-1e-a1-6e-d2-e4` en ARP.
  - Sin host SSH configurado en `~/.ssh/config` (ni en Windows ni en WSL).
- **Checklist de reactivación:**
  - ProLiant encendido y con enlace L2 verificable.
  - IP LAN actual y subred.
  - Usuario SSH y método de autenticación.
  - Decisión sobre `Ethernet 2` (DHCP vs estática).
  - Autorización explícita para revisar `firewalld` (solo revisar).


================================================================================
# FILE: wiki/entities/windows-laptop-node.md
================================================================================

---
type: entity
title: "Nodo Workstation: Laptop Windows 11"
description: "Estación de trabajo principal para desarrollo agéntico con Antigravity IDE, Ollama y consola de control"
tags: [workstation, windows11, antigravity-ide, ollama, wsl2]
created: 2026-11-22
updated: 2026-12-08
---

# Nodo Workstation: Laptop Windows 11 (`windows-laptop-node`)

## 1. Identificación y Rol

* **Sistema Operativo:** Windows 11 Pro con subsistema WSL 2 (Ubuntu 20.04 LTS).
* **Entorno de Desarrollo:** Antigravity IDE (agente AI integrado con servidores MCP y LLM Wiki).
* **Motor de Inferencia Local:** Ollama Desktop para modelos locales de asistencia (`qwen3:8b-agent`).
* **Propósito:** Estación de trabajo para el programador. Proporciona los periféricos físicos (pantalla, teclado y ratón) para administrar el servidor HP ProLiant a través de la red local.

## 2. Conectividad con el Servidor

* Conexión vía WiFi hacia el punto de acceso / repetidor compartido con el servidor.
* Sesiones de terminal OpenSSH y visualización del panel web de Cockpit en navegador.
* Gestión de repositorios en GitHub mediante `gh` CLI y flujos CI/CD.


================================================================================
# FILE: wiki/entities/thunderobot-laptop-node.md
================================================================================

---
type: entity
title: "Nodo de Trabajo: Laptop THUNDEROBOT ZERO (Windows 11 Pro)"
description: "Estación de trabajo y control con Intel Core i9-13900HX, 32 GB DDR5, NVIDIA RTX 4060 8GB y enlace Gigabit directo al servidor HP"
tags: [laptop, thunderobot-zero, rtx-4060, i9-13900hx, windows11, cuda, hybrid-ai]
created: 2026-11-26
updated: 2026-11-26
---

# Nodo de Trabajo: Laptop THUNDEROBOT ZERO (`laptop-node`)

## 1. Identificación y Rol Arquitectónico
* **Identificador de Nodo:** `laptop-node` / `THUNDEROBOT-ZERO`.
* **Sistema Operativo:** Microsoft Windows 11 Pro (64-bit, Build 26200).
* **Rol en el Ecosistema:** Estación principal de desarrollo, interfaz gráfica de usuario (Next.js Dashboard, Cockpit), orquestación de agentes IA (Antigravity IDE) y aceleración por GPU (CUDA / Tensor Cores) para inferencia rápida y generación de embeddings.
* **Topología de Red:** Puerta de enlace (`192.168.137.1`) que provee conexión a Internet compartida (ICS) y enlace Gigabit directo por cable Ethernet hacia el servidor HP ProLiant ML150 G6 (`192.168.137.50`).

---

## 2. Especificaciones de Hardware Auditadas en Vivo (PowerShell / CIM)

### A. Procesador (CPU)
* **Modelo:** 13th Gen Intel Core i9-13900HX (Raptor Lake).
* **Topología de Núcleos:** 24 núcleos físicos / 32 procesadores lógicos:
  * 8 Performance-cores (P-cores) con Hyper-Threading (hasta 5.40 GHz Turbo).
  * 16 Efficient-cores (E-cores) para tareas en segundo plano.
* **Caché L3:** 36 MB Intel Smart Cache.
* **Conjunto de Instrucciones:** AVX, AVX2, FMA3, BMI2, SSE4.2, Intel DL Boost (VNNI) para aceleración de inferencia en CPU.

### B. Memoria RAM
* **Capacidad Total:** 32 GB (34,359,738,368 bytes / 33.28 GB visibles).
* **Configuración:** 2 ranuras SODIMM pobladas en Dual-Channel:
  * Ranura 1: 16 GB Samsung DDR5-5600 MT/s (`M425R2GA3BB0-CWMOD`).
  * Ranura 2: 16 GB Samsung DDR5-5600 MT/s (`M425R2GA3BB0-CWMOD`).
* **Memoria Libre en Auditoría:** ~7.28 GB libres físicos en reposo de desarrollo.

### C. Subsistema Gráfico (GPU Dual)
1. **GPU Integrada (Bajo Consumo):**
   * Intel UHD Graphics (Raptor Lake-S Mobile Graphics Controller).
   * 1 GB RAM asignada, encargada de la pantalla principal y reproducción multimedia ligera.
2. **GPU Dedicada (Aceleración IA / CUDA):**
   * **Modelo:** NVIDIA GeForce RTX 4060 Laptop GPU.
   * **Arquitectura:** Ada Lovelace (4 nm TSMC).
   * **VRAM Dedicada:** 8 GB GDDR6 (8,188 MiB total, ~7,956 MiB libres para modelos).
   * **Capacidad de Cómputo (Compute Capability):** **8.9** (Tensor Cores de 4ª generación, núcleos RT de 3ª generación, soporte nativo FP8, FP16, INT8, INT4).
   * **Controlador NVIDIA:** Versión 562.24 (Driver 32.0.16.2124), compatible con CUDA 12.x.
   * **Temperatura en Reposo:** ~45.8 °C con consumo base de 15.0W.

### D. Almacenamiento
* **Unidad Física:** SSD NVMe M.2 de 1 TB (`KPEGYMTBW2U001TCJD`), Bus PCIe NVMe, estado Healthy.
* **Partición C: (NTFS):** 1,022 GB de capacidad total, ~23.2 GB libres (requiere políticas de retención con `rclone` hacia Google Drive de 5 TiB).

### E. Conectividad y Redes
* **Ethernet Primario (Enlace Servidor):** Realtek PCIe GbE Family Controller (`74:D4:DD:44:D8:80`) operando a **1 Gbps Full Duplex** hacia el servidor HP (`192.168.137.1` -> `192.168.137.50`).
* **Wi-Fi WAN:** Intel Wi-Fi 6 AX201 160MHz (`F0:20:FF:14:BC:16`).
* **Virtualización:** Hyper-V activado (`HypervisorPresent: True`), WSL2 operativo con Ubuntu 20.04.

---

## 3. Scripts Estándar de PowerShell para Auditoría en Windows 11

Para reproducir esta telemetría en cualquier momento sin herramientas de terceros:

```powershell
# 1. CPU y Núcleos
Get-CimInstance Win32_Processor | Select-Object Name, NumberOfCores, NumberOfLogicalProcessors, MaxClockSpeed, L3CacheSize | Format-List

# 2. GPU NVIDIA (CUDA / VRAM / Drivers)
nvidia-smi --query-gpu=name,memory.total,memory.free,driver_version,compute_cap,power.draw,temperature.gpu --format=csv,noheader,nounits

# 3. Módulos de Memoria Física
Get-CimInstance Win32_PhysicalMemory | Select-Object DeviceLocator, Capacity, Speed, Manufacturer, PartNumber | Format-Table -AutoSize

# 4. Salud de Discos y Espacio Libre
Get-PhysicalDisk | Select-Object DeviceId, FriendlyName, MediaType, Size, BusType, HealthStatus | Format-Table -AutoSize
Get-CimInstance Win32_LogicalDisk | Select-Object DeviceID, FileSystem, Size, FreeSpace, Description | Format-Table -AutoSize

# 5. Adaptadores de Red y Velocidad de Enlace
Get-NetAdapter | Select-Object Name, InterfaceDescription, Status, LinkSpeed, MacAddress | Format-Table -AutoSize
```
* **Stack de Agente Autónomo Local (Vixl + LiteLLM + Ollama + MCP):** Véase [local-autonomous-agent-stack-vixl-litellm.md](../systems/local-autonomous-agent-stack-vixl-litellm.md) para el detalle de la configuración de Vixl como host MCP, LiteLLM en puerto 4000 con bypass de thinking y Ollama con `qwen3:8b-agent` (16K context).


================================================================================
# FILE: wiki/systems/remote-workspace-jobs-and-docker-testing.md
================================================================================

---
type: system
title: "Ejecución Remota de Cambios y Pruebas Docker desde Android (Fase 2)"
description: "Análisis técnico de entorno Docker Desktop en Windows 11/WSL2, riesgos de timeouts SSE, aislamiento de comandos y arquitectura propuesta de Jobs asíncronos para Fase 2"
tags: [docker, wsl2, remote-jobs, testing, dqro, security, phase-2, architecture]
created: 2026-11-30
updated: 2026-11-30
---

# Ejecución Remota de Cambios y Pruebas Docker desde Android (Fase 2)

## 1. Estado Actual vs. Fase 2

En la **Fase 1** (implementada y verificada en producción sobre GitHub Pages + Tailscale Serve), [OllamaConsole](../../dashboard/src/components/OllamaConsole.tsx) y `ollama-agent/` operan estrictamente en **solo lectura**: permiten listar los 17 proyectos de `/home/merolhack/fl`, leer hasta 5 archivos seguros (≤ 24 KB, bloqueando `.env`, `wp-config.php`, `*.pem`, `*.key`, `*.token` y traversal `..`) y solicitar análisis o propuestas de cambio (`mode: "propose_diff"`) mediante orquestación híbrida (Ollama local + Groq + NVIDIA NIM).

Actualmente el agente **no** modifica archivos en disco, **no** ejecuta `git` y **no** invoca `docker` ni suites de pruebas. Este documento analiza qué ocurriría al habilitar la **Fase 2** (aplicar parches y ejecutar pruebas unitarias/Docker sobre la laptop Windows 11 desde Android) y define la arquitectura segura recomendada.

---

## 2. Diagnóstico Real del Entorno Windows 11 + WSL2 + Docker

Inspección directa efectuada el 2026-11-30 en la estación Windows 11 (i9-13900HX, 32 GB DDR5, RTX 4060 8 GB VRAM) y en el proyecto de referencia `dqro.mx`:

| Recurso / Verificación | Estado Observado | Implicación Operativa |
|---|---|---|
| `Docker Desktop.exe` en Windows | Instalado en `C:\Program Files\Docker\Docker\` | Disponible en el host, pero requiere inicio activo. |
| Servicio `com.docker.service` / Pipe Linux | `Stopped`; `npipe:////./pipe/dockerDesktopLinuxEngine` no disponible | Cualquier prueba Docker falla de inmediato si Docker Desktop no se inició antes. |
| Binario `docker` en WSL (`Ubuntu-20.04`) | No encontrado mientras Docker Desktop está apagado | La integración WSL2 de Docker solo se expone cuando Docker Desktop está en ejecución. |
| Runtime `php` en WSL (`Ubuntu-20.04`) | No instalado nativamente en WSL | `dqro.mx` depende del contenedor `dqro-wordpress` (`wordpress:php8.3-apache`) para ejecutar `php -l` y `wp-cli`. |
| Almacenamiento libre en `C:\` | `32.18 GB` libres | Suficiente para `mariadb:10.11` + `wordpress:php8.3-apache`, pero exige limpieza periódica para evitar saturación de `ext4.vhdx`. |
| `dqro.mx/scripts/test-local.sh` | Arranca `docker compose up -d` (timeout 30 s), instala `wp-cli` si falta y ejecuta lint PHP 8.3 + checks | Puede tardar entre 40 segundos y varios minutos según el estado de caché y contenedores. |

---

## 3. Riesgos y Cuellos de Botella Identificados

1. **Daemon Docker apagado o reinicio de Windows:**
   * Si la laptop se reinicia o Docker Desktop se cierra antes de viajar, `docker-probe.sh` aborta con error de daemon no disponible.
   * Las pruebas de lógica pura (`unittest`, `tsc --noEmit`, `node --test`) deben permanecer desacopladas de Docker para poder ejecutarse aun con Docker detenido.
2. **Incompatibilidad de SSE síncrono con ejecuciones de varios minutos:**
   * El transporte actual `/api/chat` por SSE tiene timeout de inactividad de 45 s en el navegador (`ollama.ts`).
   * Levantar contenedores, provisionar `wp-cli` y correr `test:local` o Playwright E2E excede fácilmente ese margen; además, una micro-desconexión 4G/Telcel o el bloqueo de pantalla del teléfono rompería el stream y perdería el log de pruebas.
3. **Contención de RAM y VRAM (`32 GB` DDR5 / `8 GB` VRAM):**
   * `Docker Desktop (WSL2 vmmem)` + `mariadb` + `wordpress` + Chromium/Playwright consumen varios GB de RAM.
   * Orquestar el razonamiento en la nube (**Groq** / **NVIDIA NIM**) evita cargar `qwen3:8b-agent` (~5.6 GB VRAM) en paralelo con pruebas pesadas de Docker.
4. **Riesgo de scripts destructivos o de despliegue en `package.json`:**
   * En proyectos como `dqro.mx`, `package.json` mezcla scripts de validación (`test:local`, `test:config`, `test:cabeceras`) con acciones irreversibles o productivas (`deploy:ionos` por SFTP, `docker:prune` global sobre volúmenes/imágenes de otros proyectos).
   * Permitir que el LLM invoque shell arbitraria pondría en riesgo producción y otros contenedores locales.
5. **Puente Windows ↔ WSL:**
   * `ollama-agent` corre actualmente como proceso Python en Windows, mientras que los pipelines como `test-local.sh` requieren entorno Bash en `Ubuntu-20.04` con integración Docker WSL2 activa.

---

## 4. Arquitectura Propuesta para Fase 2 (Edición Controlada + Jobs Asíncronos)

Para habilitar cambios reales y pruebas Docker desde el celular de forma segura, se divide la operación en tres etapas explícitas con intervención humana:

```text
[1. Proponer Diff] ──► [2. Aplicar en rama aislada] ──► [3. Job Asíncrono Allowlist] ──► [4. Commit Humano]
   (Ya activo)           (git branch / worktree)         (POST /api/jobs → poll)       (Sin push ni SFTP)
```

### 4.1. Aplicación controlada de parches (`POST /api/projects/{project}/apply-patch`)
* El agente **no** edita directamente sobre `main` ni `master`.
* Crea o reutiliza una rama aislada (ej. `mobile/<fecha>`) o `git worktree`, aplica el diff validado contra archivos permitidos (manteniendo el bloqueo de `.env`, `wp-config.php`, `*.pem`, `*.key`) y devuelve el `git diff` resultante al Dashboard.

### 4.2. Runner de Jobs Asíncronos con Allowlist por Proyecto
En lugar de usar SSE síncrono, incorporar un gestor local de trabajos en `ollama-agent/`:
* **`POST /api/jobs`:** Recibe `{ project, profile_id }` (nunca un comando libre) y devuelve inmediatamente `{ job_id, status: "queued" }`.
* **`GET /api/jobs/{job_id}`:** Devuelve `{ status: "queued" | "running" | "passed" | "failed", exit_code, duration_s, log_tail }`, tolerando desconexiones 4G y cambios de pestaña en Android.
* **Catálogo cerrado de perfiles permitidos (sin shell libre):**
  * **`xeon-nexus-sentinel`:** `ollama-agent-unittest` (`python -m unittest`), `dashboard-build` (`npx tsc --noEmit && npm run build`).
  * **`dqro.mx` (rápido sin Docker):** `test:config`, `test:cabeceras`, `test:domicilio`.
  * **`dqro.mx` (Docker):** `test:local` (con pre-chequeo de `docker info`, timeout acotado por etapa y desmontaje opcional `docker compose down --remove-orphans` al finalizar para proteger los 32 GB libres en `C:\`).
* **Comandos estrictamente prohibidos desde el agente móvil:** `deploy:ionos`, `docker:prune` global, `git push --force` y cualquier edición o lectura de credenciales.

### 4.3. Gestión del daemon Docker Desktop
Antes de ejecutar un perfil etiquetado `requires_docker: true`:
1. Comprobar `docker info` con timeout de 5 s.
2. Si el daemon está apagado, decidir por configuración explícita del nodo (`ALLOW_DOCKER_AUTOSTART=true|false`):
   * Si es `false` (por defecto): devolver error claro `Docker Desktop está detenido en Windows` sin mutar servicios.
   * Si es `true`: lanzar `Docker Desktop.exe` y esperar de forma acotada (máximo 45 s) hasta que el pipe responda antes de iniciar `docker compose up -d`.

---

## 5. Siguientes Pasos Propuestos (Hoja de Ruta)

1. **Consolidación operativa actual (Corto plazo):**
   * En Chrome Android, guardar explícitamente el perfil del nodo (`Guardar perfil`) para que `localStorage` persista entre recargas y autoconecte sin mostrar el aviso de Google Password Manager.
   * Rotar el `OLLAMA_AGENT_TOKEN` actual (actualizando `.env`, `%LOCALAPPDATA%\Xeon-Nexus-Sentinel\ollama-agent.token` y el perfil guardado en Android).
   * Crear un lanzador persistente / tarea programada de usuario en Windows para que `ollama-agent` (`127.0.0.1:8765`, leyendo `.env`) arranque automáticamente al iniciar sesión sin depender de una terminal interactiva.
   * Evaluar la confirmación e ingreso en Git de los cambios locales pendientes (`ollama-agent/`, `.env.example`, `wiki/`, `wiki/log.md`, `AGENTS.md`).
2. **Implementación de Fase 2 (Edición + Runner de Pruebas):**
   * Definir archivo de manifiesto seguro por proyecto (allowlist de comandos de validación y flag `requires_docker`).
   * Implementar `POST /api/projects/{project}/apply-patch` sobre rama temporal aislada.
   * Implementar la cola local de Jobs asíncronos (`POST /api/jobs`, `GET /api/jobs/{id}`) en `ollama-agent` y el panel de resultados/logs en `OllamaConsole.tsx`.
   * Probar en vivo con `xeon-nexus-sentinel` (sin Docker) y luego con `dqro.mx` (`test:local` con Docker Desktop activo).
3. **Expansión al nodo HP ProLiant (AlmaLinux 9):**
   * Instalar Tailscale y ejecutar [setup-remote-admin-almalinux.sh](../../server/scripts/setup-remote-admin-almalinux.sh) en el servidor físico para habilitar administración SSH/Cockpit desde Android por Telcel 5G.
   * Opcionalmente desplegar una instancia separada de `ollama-agent` con usuario sin privilegios en AlmaLinux 9 para añadirla como segundo perfil en el selector del Dashboard.

Véase también [remote-prompt-dispatch.md](./remote-prompt-dispatch.md) para la especificación de la Fase 1 y [hybrid-cloud-inference-nvidia-nim.md](./hybrid-cloud-inference-nvidia-nim.md) para los modelos cloud configurados.


================================================================================
# FILE: wiki/systems/remote-prompt-dispatch.md
================================================================================

---
type: system
title: "Despacho seguro de prompts desde el dashboard a nodos domésticos"
description: "Estado actual y alternativas para enviar solicitudes de inferencia desde Android a Ollama en Windows o AlmaLinux sin habilitar ejecución remota arbitraria"
tags: [remote-prompts, android, tailscale, ollama, cloud-relay, security, jobs]
created: 2026-11-30
updated: 2026-11-30
---

# Despacho seguro de prompts desde el dashboard a nodos domésticos

## Conclusión

El Cloud Relay sigue limitado a login y telemetría; no se amplió para transportar prompts. Se implementó en el dashboard estático una consola que envía prompts por HTTPS a un agente local de inferencia, publicado de forma privada con Tailscale Serve. El agente usa Ollama únicamente en loopback, exige un token por nodo y una allowlist de modelos; no ejecuta shell ni herramientas.

La implementación está en el repositorio, pero no se ha instalado ni iniciado en Windows/AlmaLinux ni se ha probado desde Android. La función solo estará operativa tras configurar el agente y Tailscale Serve en el equipo que ejecuta Ollama.

El agente debe aceptar exclusivamente trabajos de inferencia con modelos permitidos. Un prompt no debe ejecutar shell, scripts, herramientas MCP, lectura arbitraria de archivos ni URLs proporcionadas por el cliente.

## Evidencia del stack actual

| Componente | Evidencia del repositorio | Consecuencia |
|---|---|---|
| Dashboard | `output: 'export'`; [cliente API](../../dashboard/src/lib/api.ts) consulta telemetría y [OllamaConsole](../../dashboard/src/components/OllamaConsole.tsx) envía prompts al agente privado. | Es solo cliente estático. El navegador necesita estar conectado a Tailscale, la URL HTTPS del agente y el token del nodo; no hay proxy de prompts en Cloud Relay. |
| Cloud Relay | [rutas FastAPI](../../cloud-relay/app/main.py): raíz, salud, login, ingestión y lectura de telemetría. No contiene rutas de trabajos ni clientes de nodos. | No puede recibir, almacenar, entregar ni devolver prompts/resultados. |
| Estado del Relay | [TelemetryStore](../../cloud-relay/app/store.py) guarda hasta 100 muestras en RAM y se pierde al reiniciar. | No sirve como cola duradera ni como historial de jobs. |
| Agente AlmaLinux | [collector.py](../../server/daemon/collector.py) envía telemetría hacia el Relay; [unidad systemd](../../server/systemd/xeon-sentinel.service) lo ejecuta como `root`. | No reutilizar el daemon como receptor de comandos; cualquier agente nuevo debe estar separado y con usuario sin privilegios. |
| Inferencia en el nodo | Ollama escucha en `127.0.0.1:11434`; [agente local](../../ollama-agent/app/main.py) usa ese destino fijo y no acepta URLs del navegador. | Tailscale Serve publica el agente HTTPS, no el puerto de Ollama. Mantener Ollama en loopback y no abrir `11434` al tailnet o a Internet. |
| Acceso SSH | Los scripts de setup configuran Tailscale/OpenSSH y firewall, no agentes ni prompts. | SSH es una vía de administración separada; no habilita esta funcionalidad del dashboard. |

El contrato de las rutas existentes está en [API & Service Communication Contracts](../../.github/modernize/assessment/engines/facts/api-service-contracts.md).

## Consola web y agente local implementados

El dashboard incorpora [OllamaConsole](../../dashboard/src/components/OllamaConsole.tsx) y [su cliente HTTP](../../dashboard/src/lib/ollama.ts). Para evitar reescribir o copiar credenciales desde Android en cada sesión sin exponer secretos en GitHub Pages, la consola permite guardar perfiles nombrados (`{ nombre, endpoint, token }`) en `localStorage` del navegador y autoconectar el perfil activo al cargar la página (manteniendo cero secretos en el repositorio y bundle estático).

La interfaz y el agente (`ollama-agent/`) ahora integran:
- **Orquestación multi-modelo (`ollama-agent/app/providers.py`):** Soporta `auto:orchestrate`, modelos locales de Ollama (`qwen3:8b-8k`, `qwen3:8b-agent`), Groq LPU (`groq:openai/gpt-oss-120b`, `groq:qwen/qwen3.8-27b`, `groq:openai/gpt-oss-20b`) y NVIDIA NIM (`nvidia:nvidia/nemotron-3.5-lightning-30b-a3b`, `nvidia:moonshotai/kimi-k3.1-pro`, `nvidia:nvidia/nemotron-3.5-super-vl-120b-a12b`), con **Gatekeeper de privacidad** (fuerza Ollama local si detecta patrones de claves/secretos) y **fallback automático** hacia NVIDIA/Ollama si falla la nube antes de emitir tokens.
- **Selector controlado de proyectos en WSL (`ollama-agent/app/projects.py`):** Descubre los directorios bajo `/home/merolhack/fl` (`\\wsl.localhost\ubuntu-20.04\home\merolhack\fl`), permite adjuntar hasta 5 archivos de contexto (tope 24 KB, bloqueando `.env`, `wp-config.php`, `*.pem`, `*.key`, `*.token` y traversal `..`) y alternar entre análisis y **Proponer Diff (solo lectura)** sin modificar el disco.

El servicio independiente en `ollama-agent/` expone:

| Ruta | Autorización | Comportamiento |
|---|---|---|
| `GET /api/models` | Bearer token del agente | Devuelve el catálogo local permitido más los modelos cloud configurados (`groq`, `nvidia`) y bandera `auto`. |
| `GET /api/projects` | Bearer token del agente | Lista subdirectorios de primer nivel en WSL (`/home/merolhack/fl`) y su rama Git actual. |
| `GET /api/projects/{project}/files` | Bearer token del agente | Lista archivos de texto seguros del proyecto seleccionado excluyendo secretos y artefactos binarios. |
| `POST /api/chat` | Bearer token del agente | Ejecuta inferencia orquestada (hasta 4000 chars de prompt + contexto opcional de proyecto) y transmite eventos SSE (`meta`, `token`, `done`, `error`). |

El agente no acepta URL de destino, texto de shell, herramientas ni comandos (`extra = "forbid"`). Mantiene Ollama en `http://127.0.0.1:11434`, limita la salida a 256 tokens en chat local simple y 1536 tokens en modo nube/proyecto/`propose_diff`, aplica `chat_template_kwargs: {"enable_thinking": false}` en modelos `nvidia/nemotron*` y `think: false` en `qwen3*` textuales. En el cliente web (`ollama.ts`), los timeouts son de 20 s de conexión y 45 s de inactividad de lectura. El CORS requiere orígenes exactos mediante `DASHBOARD_ORIGINS`; `*` no está permitido. El token debe tener al menos 32 caracteres y no hay un valor predeterminado.

### Verificación local

- `npx tsc --noEmit` y `npm run build` en `dashboard/` pasaron correctamente; los cambios se publicaron en `main` (`90c73f7`, workflow `46570459470` `completed/success`) y se verificó en vivo el chunk `page-eb6e38e3588b7715.js` en `https://merolhack.github.io/xeon-nexus-sentinel/`.
- Las 12 pruebas unitarias de `ollama-agent` pasaron en `0.264 s`: cubren autenticación, allowlist, orquestación multi-proveedor, fallback Groq `429` → Ollama local, Gatekeeper de privacidad, listado seguro de proyectos WSL, bloqueo de `wp-config.php` / traversal `..`, streaming SSE, CORS y rechazo de campos de comando.
- Se verificaron en vivo por Tailscale Serve HTTPS (`tailnet only`): `GET /api/models` (`auto=True`, `groq=3`, `nvidia=3`, `ollama=2`), `GET /api/projects` (`17` proyectos incluyendo `dqro.mx`), `GET /api/projects/dqro.mx/files` (sin `.env` ni `wp-config.php`), `POST /api/chat` con `auto:orchestrate` (`groq:openai/gpt-oss-120b`) y `POST /api/chat` con contexto de `dqro.mx/AGENTS.md` en modo `propose_diff` (`nvidia:nvidia/nemotron-3.5-lightning-30b-a3b`, `[done=True]`).

### Setup inicial en Windows

Ejecuta estos pasos en el equipo donde está Ollama; no abras el puerto 11434. Desde la raíz del repositorio:

```powershell
Set-Location .\ollama-agent
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --timeout 5 --retries 0 -r .\requirements.txt

$bytes = New-Object byte[] 32
$rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
$rng.GetBytes($bytes)
$env:OLLAMA_AGENT_TOKEN = [Convert]::ToBase64String($bytes)
$rng.Dispose()
$env:OLLAMA_ALLOWED_MODELS = "qwen3:8b-8k"
$env:DASHBOARD_ORIGINS = "https://merolhack.github.io"
Set-Clipboard -Value $env:OLLAMA_AGENT_TOKEN
.\.venv\Scripts\python.exe -m uvicorn app.main:create_app --factory --host 127.0.0.1 --port 8765
```

Usa en `OLLAMA_ALLOWED_MODELS` solo el nombre exacto de un modelo que aparezca en `ollama list`. Pega el token copiado en el campo de contraseña del dashboard; no lo envíes por chat ni lo guardes en Git. Después de pegarlo, limpia el portapapeles con `Set-Clipboard -Value ''`.

En otra PowerShell elevada, publica el puerto local del agente solo dentro de la tailnet:

```powershell
tailscale serve --https=443 http://127.0.0.1:8765
tailscale serve status
```

En el dashboard abierto desde Android, con Tailscale conectado, ingresa el hostname HTTPS MagicDNS que muestra Serve, el token recién generado y pulsa **Conectar**. El origen de producción es `https://merolhack.github.io`; para desarrollo local agrega explícitamente `http://localhost:3000` y `http://127.0.0.1:3000` a `DASHBOARD_ORIGINS`. Reiniciar el agente tras cambiar variables de entorno.

El token anterior se genera para la sesión actual de PowerShell y no se conserva al cerrar la ventana. Para operación persistente, almacénalo mediante el mecanismo local protegido del sistema y configura el servicio para leerlo; no lo fijes en el bundle estático.

## Revalidación de la evidencia de Tailscale

La revisión de [remote-mcp-over-tailscale.md](./remote-mcp-over-tailscale.md) y [remote-admin-setup-scripts.md](./remote-admin-setup-scripts.md), junto con la comprobación en vivo del 2026-11-30 (14:57) tras conectar el cliente de Windows 11, confirma:

- **Tailscale en Windows 11:** Servicio `Tailscale` en estado `Running`, CLI disponible en `C:\Program Files\Tailscale\tailscale.exe`, `BackendState=Running` y `SelfOnline=True`.
- **Nodos visibles en la tailnet:** `windows` (`Online=True`) y `android` (`Online=True`). El servidor HP ProLiant con AlmaLinux 9 aún no está enrolado en la tailnet.
- **Estado de inferencia local y Tailscale Serve (actualizado 17:06):** Ollama responde en `127.0.0.1:11434`, `ollama-agent` está en ejecución activa en `127.0.0.1:8765` sirviendo `qwen3:8b-8k` y `qwen3:8b-agent`, y `tailscale serve --bg --https=443 http://127.0.0.1:8765` (`tailnet only`) ya está activo y verificado por HTTPS con el origen `https://merolhack.github.io`. Falta únicamente la prueba interactiva final desde el navegador de Android y, opcionalmente, rotar el token local si se expuso en conversación.

## Validación de scripts y entorno

Auditoría CHECK-ONLY ejecutada el 2026-11-30:

| Entorno real | Resultado | Límite |
|---|---|---|
| Windows 11 Pro de esta sesión | Salida 0; PASS=1, WARN=4, FAIL=0. Confirmó Windows 11; Tailscale y el servicio `sshd` no están disponibles. La consulta de la característica OpenSSH requiere elevación. | No se instaló software ni se cambió firewall/servicios. No prueba acceso desde Telcel. |
| Ubuntu 20.04 en WSL | `bash -n` pasó. CHECK-ONLY terminó con salida 0; PASS=0, WARN=7, FAIL=0 e identificó que no es AlmaLinux 9. | Es solo una comprobación de sintaxis y ejecución en WSL; no representa el HP físico. |
| HP ProLiant AlmaLinux 9 | Sin ejecución en este turno. | La validación física sigue pendiente. |

Los logs se generaron en la ubicación de cada script y se leyeron. La auditoría confirma que los scripts no aplicaron cambios; no se debe marcar la configuración remota como lista hasta ejecutarlos en los hosts físicos y completar una prueba desde Android por Telcel.

## Flujo del MVP por Tailscale

Flujo implementado en código:

1. El usuario activa Tailscale en Android. Windows y AlmaLinux se autentican en la misma tailnet, con ACL limitadas a la identidad del usuario y a los puertos de cada agente.
2. El dashboard estático hace `GET /api/models` y `POST /api/chat` HTTPS al agente del nodo mediante el hostname privado de Tailscale Serve. El agente escucha solo en loopback y no debe publicarse en la WAN.
3. El agente valida token, origen CORS, tamaño del prompt y modelo contra una allowlist fija. Rechaza parámetros de destino arbitrarios.
4. El agente llama únicamente a Ollama en `127.0.0.1:11434`; nunca pasa una petición desde el navegador directamente al puerto de Ollama.
5. La respuesta se transmite por SSE. Una interrupción móvil o un timeout puede perder la respuesta; el MVP no tiene cola durable ni recuperación del trabajo después de cerrar la página.

Para este uso individual, el transporte síncrono con streaming mantiene el flujo simple. El lector cliente espera hasta 20 s para la conexión inicial (cubriendo permisos del navegador y relés DERP en red móvil) y aborta si no recibe datos durante 30 s; el agente aplica un timeout de lectura equivalente de 30 s. Si la desconexión móvil no debe perder un trabajo, el siguiente paso sería un registro local durable con estados `queued`, `running`, `succeeded`, `failed` y `cancelled`, expiración e idempotencia. Esa cola no está implementada.

**Controles de seguridad implementados y pendientes:**

- **Implementado en código:** bearer token por agente, allowlist de modelos, prompt de máximo 4000 caracteres, salida de máximo 256 tokens, CORS por origen exacto sin credenciales, streaming SSE y timeouts de conexión/inactividad. No se guardan prompts ni respuestas en logs.
- **Requiere configuración en cada nodo:** Tailscale ACL, hostname HTTPS de Serve, token aleatorio de al menos 32 caracteres, lista de modelos y origen exacto de Pages. No se han aplicado estas configuraciones en Windows ni AlmaLinux.
- **Pendiente para operación persistente:** límite global de frecuencia/concurrencia, cancelación remota, cola durable, auditoría de `job_id` y almacenamiento protegido del token como servicio. La UI permite una solicitud activa por pestaña, pero eso no sustituye un límite del servidor.
- Ejecutar agentes separados de los daemons privilegiados, con cuenta de servicio no administradora/root.
- No instalar un servidor MCP en este camino; no ejecutar herramientas del modelo y no aceptar órdenes de shell.

El navegador móvil debe tener Tailscale conectado para alcanzar los nombres privados. El dashboard puede seguir alojado en GitHub Pages, pero el endpoint del agente debe autorizar el origen exacto de Pages y la identidad de la tailnet. Si Android pierde VPN, datos móviles o señal, la solicitud no llegará al nodo; el estado del agente debe mostrarse como desconectado, no como error genérico del modelo.

## Alternativa: Cloud Relay con cola durable

Esta alternativa sirve si se necesita enviar trabajos sin que el teléfono esté en la tailnet o si se quiere conservar jobs en un servicio central:

1. Dashboard autenticado crea un job en una base persistente y recibe `job_id`.
2. Agentes de Windows y AlmaLinux se conectan **hacia fuera** por HTTPS y reclaman jobs solo para su propia identidad.
3. Cada agente invoca Ollama localmente y publica estados/resultados autenticados.
4. El dashboard consulta el job o recibe eventos por SSE; la cola maneja expiración, lease, reintentos limitados, deduplicación y cancelación.

Esto exige una base de datos o cola durable, credenciales de agente por nodo, autorización por usuario y nodo, retención definida y auditoría. El plan Free y el almacenamiento RAM actuales no satisfacen esos requisitos. Los prompts y resultados pasarían por el proveedor del Relay; no deben incluir secretos ni información que no se quiera alojar allí.

## Decisión entre alternativas

| Criterio | Tailscale directo | Relay + cola durable |
|---|---|---|
| Complejidad del MVP | Menor para un solo propietario | Mayor: API, persistencia, workers, leases y retención |
| Requiere VPN en Android | Sí | No, solo conectividad al Relay |
| Nodo detrás de NAT | Accesible por tailnet si el túnel está operativo | Los agentes hacen polling saliente |
| Resiliencia ante desconexión del teléfono | Requiere registro local para recuperar resultados | La cola central conserva jobs |
| Privacidad del prompt | Se mantiene en la ruta privada hasta el nodo | El contenido transita y queda en el proveedor/DB configurado |
| Estado actual del proyecto | UI y agente local implementados; aún falta configurar y probar el agente en el host | Requiere además reemplazar la persistencia volátil del Relay |

**Recomendación:** empezar con Tailscale directo y un servicio de inferencia limitado por host. Reconsiderar el Relay solo cuando sea requisito enviar trabajos sin VPN, conservarlos centralmente o admitir varios usuarios. No usar el dashboard como consola de shell.

## Consultas de modelos en esta ejecución

Se envió únicamente una pregunta de arquitectura genérica, sin código del repositorio, nombres de host, credenciales ni tokens.

## Evolución P3.2–P3.4 (2026-12-02)

- **Controles de ahorro en Dashboard (`OllamaConsole.tsx`, `ollama.ts`):** Selectores de `task_category` (8 categorías incluyendo `navegacion`), `stack` (`python | nodejs | wordpress | otro`), validador de rango `#L<inicio>-L<fin>` (`1 <= inicio <= fin <= 5000`) por archivo adjunto y badge de cuota (`<= 20%` destacado) alimentado por `GET /api/telemetry/summary`.
- **Validación automatizada (`CI Ollama Agent`):** `.github/workflows/ollama-agent-ci.yml` ejecuta `python -m unittest discover -s tests -v` (`20/20` OK) y `bash scripts/scan-secrets.sh repo` (`0` hallazgos) en cada cambio sobre `ollama-agent/**`, con compatibilidad `cache: 'pip'` verificada tras el fix `5894765`.


| Fuente | Resultado verificable |
|---|---|
| Ollama local | `/api/tags` respondió y mostró modelos instalados. La petición de arquitectura a `qwen3:8b-8k` agotó el límite de 10 s sin respuesta. `gemma4:cloud` devolvió HTTP 402 Payment Required. No se obtuvo recomendación de esos modelos. |
| NVIDIA NIM | No hay herramienta de consulta NVIDIA disponible en esta sesión; no se obtuvo respuesta. |
| Groq | No hay herramienta de consulta Groq disponible en esta sesión; no se obtuvo respuesta. |
| Gemini Notebook | El modo `--ask-only` se detuvo manualmente tras unos 30 s y no devolvió respuesta. No fue un timeout del servidor: `ask_question` tiene un límite configurado de 120 s y el intento no llegó a él. No se sincronizó esta página. |

La comparación anterior documentada en [remote-admin-android-cloud-relay.md](./remote-admin-android-cloud-relay.md) registra una consulta previa de Gemini Notebook que recomendó VPN overlay y SSH/Cockpit para el Xeon, con escritorio remoto como respaldo visual de Windows. Es contexto histórico, no una respuesta obtenida en esta revalidación.

No se enviaron prompts de usuario destinados a ejecutarse en los nodos. La pregunta de arquitectura a NotebookLM sí se intentó con texto genérico saneado, pero no devolvió respuesta. En esa ejecución la sincronización de esta página se difirió porque el sincronizador tenía un timeout de mutación de 120 s. Posteriormente el límite se redujo a 10 s; el resultado de la sincronización selectiva de esta versión se registra en `wiki/log.md`.

## Pasos siguientes y evolución a Fase 2

1. **Completado (2026-11-30):** Agente local en Windows (`127.0.0.1:8765`), Tailscale Serve HTTPS (`tailnet only`), despliegue del frontend en GitHub Pages (`90c73f7`), orquestador multi-proveedor (`Ollama + Groq + NVIDIA NIM`), selector de los 17 proyectos WSL en `/home/merolhack/fl` y prueba real exitosa desde Android por red móvil (`dqro.mx` analizado con `nvidia:nvidia/nemotron-3.5-lightning-30b-a3b`).
2. **Higiene y persistencia en Windows 11:** Guardar explícitamente el perfil en Chrome Android (`Guardar perfil`), rotar el `OLLAMA_AGENT_TOKEN` usado durante las pruebas iniciales y configurar el arranque automático de `ollama-agent` al iniciar sesión en Windows.
3. **Fase 2 (Edición segura + Pruebas Docker):** Documentada en [remote-workspace-jobs-and-docker-testing.md](./remote-workspace-jobs-and-docker-testing.md): aplicación de parches en rama temporal aislada y ejecución de pruebas mediante Jobs asíncronos con allowlist cerrada (evitando timeouts SSE y contemplando el estado de Docker Desktop en Windows 11 / WSL2).
4. **Expansión al servidor físico:** Enrolar el HP ProLiant (AlmaLinux 9) en Tailscale y aplicar [remote-admin-setup-scripts.md](./remote-admin-setup-scripts.md); opcionalmente desplegar allí un segundo agente con usuario sin privilegios.
5. **Cola durable en la nube:** Diferida; evaluar únicamente si en el futuro se requiere operar sin VPN Tailscale. El Cloud Relay actual sigue fuera del flujo de prompts.


================================================================================
# FILE: wiki/systems/litellm-opentelemetry-jaeger-observability.md
================================================================================

---
title: Observabilidad de LiteLLM con OpenTelemetry y Jaeger
type: system
status: active
updated: 2026-12-03
tags:
  - litellm
  - opentelemetry
  - jaeger
  - observability
  - ollama
---

# Observabilidad de LiteLLM con OpenTelemetry y Jaeger

Documentación modular de la integración de trazado distribuido para el proxy **LiteLLM** mediante **OpenTelemetry (OTLP HTTP)** y **Jaeger All-in-One** en el nodo local.

---

## 1. Arquitectura de Trazado

```text
Cliente (Aider CLI / Vixl / curl)
        │  HTTP POST /v1/chat/completions (:4000)
        ▼
LiteLLM Proxy (callback: "otel")
        │  OTLP HTTP POST /v1/traces (:4318)
        ▼
Jaeger All-in-One (Collector + Query UI :16686)
```

- **Proxy LiteLLM:** `http://127.0.0.1:4000`
- **Collector OTLP HTTP:** `http://localhost:4318/v1/traces`
- **Jaeger UI:** `http://localhost:16686`

---

## 2. Dependencias en `litellm-env`

Al habilitar `callbacks: ["otel"]` en LiteLLM, el entorno virtual `C:\Users\lenin\Documents\AIDevelopment\ollama\qwen3-8b-8k\litellm-env` requiere los paquetes de OpenTelemetry (sin ellos LiteLLM falla al arrancar con `ModuleNotFoundError: No module named 'opentelemetry.sdk'`):

```powershell
& "C:\Users\lenin\Documents\AIDevelopment\ollama\qwen3-8b-8k\litellm-env\Scripts\pip.exe" install opentelemetry-api opentelemetry-sdk opentelemetry-exporter-otlp
```

---

## 3. Configuración en `config.yaml`

En `C:\Users\lenin\Documents\AIDevelopment\ollama\qwen3-8b-8k\config.yaml`:

```yaml
litellm_settings:
  drop_params: true
  callbacks: ["otel"]
  fallbacks:
    - groq-gpt-oss-120b: ["qwen3-agent-no-think"]

otel:
  exporter: otlp_http
  endpoint: http://localhost:4318/v1/traces
```

---

## 4. Verificación Funcional (2026-12-03)

Prueba ejecutada desde WSL2 contra LiteLLM (`qwen3-agent-no-think` → `ollama_chat/qwen3:8b-8k`):

```bash
curl -X POST http://localhost:4000/v1/chat/completions \
  -H "Authorization: Bearer <TOKEN_LOCAL>" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "qwen3-agent-no-think",
    "messages": [{"role": "user", "content": "Hola, esto es una prueba de Jaeger"}]
  }'
```

- **Resultado:** `HTTP 200 OK` (`prompt_tokens: 25`, `completion_tokens: 58`, `total_tokens: 83`).
- **Jaeger UI (`http://localhost:16686`):** accesible y mostrando trazas activas.

---

## 5. Variables de Entorno en `start-litellm.ps1` y Validación de Trazas `litellm-proxy`

En la verificación inicial de Jaeger UI solo aparecía `Service (1): jaeger-all-in-one` (trazas internas de la propia UI). Para que LiteLLM exporte sus spans con nombre de servicio propio, se añadieron en `C:\Users\lenin\Documents\AIDevelopment\ollama\qwen3-8b-8k\start-litellm.ps1`:

```powershell
$env:OTEL_EXPORTER = "otlp_http"
$env:OTEL_ENDPOINT = "http://127.0.0.1:4318/v1/traces"
$env:OTEL_SERVICE_NAME = "litellm-proxy"
```

### Validación confirmada en Jaeger (`2026-12-03`)
Tras reiniciar LiteLLM con estas variables y enviar una petición de prueba (`"Responde solo OK"`, `22` tokens totales):
- **`GET http://127.0.0.1:16686/api/services`:** devolvió `["jaeger-all-in-one", "litellm-proxy"]`.
- **`GET http://127.0.0.1:16686/api/traces?service=litellm-proxy&limit=5`:** confirmó la traza `b1e5e93535fc0c151bc19aca94e9e68d` (`operationName: raw_gen_ai_request`, tags `llm.ollama_chat.*`).

Comandos rápidos de verificación en PowerShell:
```powershell
(Invoke-WebRequest -Uri "http://127.0.0.1:16686/api/services" -UseBasicParsing -TimeoutSec 5).Content
(Invoke-WebRequest -Uri "http://127.0.0.1:16686/api/traces?service=litellm-proxy&limit=5" -UseBasicParsing -TimeoutSec 5).Content
```

---

## 6. Servidor MCP `litellm` en Antigravity IDE (2026-12-03)

Se integró `litellm-mcp-server@latest` en `C:\Users\lenin\.gemini\antigravity\mcp_config.json` exponiendo `11` herramientas (`chat_completion`, `completion`, `list_models`, `health_check`, `create_embedding`, `model_info`, `create_image`, `create_speech`, `rerank`, `key_generate`, `key_info`).

### Lección aprendida: `http://127.0.0.1:4000` vs `http://localhost:4000`
- Con `LITELLM_BASE_URL: "http://localhost:4000"`, Node.js en Windows resuelve `localhost` a IPv6 (`::1`) y falla con `Error: Failed to connect to LiteLLM: fetch failed`, porque Uvicorn escucha en IPv4 (`0.0.0.0:4000`).
- **Solución:** fijar `"LITELLM_BASE_URL": "http://127.0.0.1:4000"` y recargar los servidores en *Manage MCP servers* (`Refresh`).
- **Validación:** tras recargar (`litellm 11/11`), `litellm:list_models` devolvió correctamente los `5` modelos activos (`qwen3-agent-no-think`, `kimi-k3-pro-nvidia`, `nemotron-super-vl-nvidia`, `nemotron-lightning-nvidia`, `groq-gpt-oss-120b`).

### Rol frente a `ollama-local`, `nvidia-nim` y `groq-cloud`
- **`litellm` MCP:** usar cuando se requiere trazabilidad automática en Jaeger (`litellm-proxy`), fallbacks automáticos (`groq-gpt-oss-120b → qwen3-agent-no-think`) o gateway unificado (`list_models`, `health_check`, `create_embedding`, `rerank`).
- **`ollama-local`:** mantener para tareas **offline o con secretos/credenciales** (no depende del proxy `:4000`).
- **`nvidia-nim`:** mantener para **visión multimodal** (`analizar_imagen_nvidia`).


================================================================================
# FILE: wiki/systems/local-autonomous-agent-stack-vixl-litellm.md
================================================================================

---
type: system
title: "Stack de Agente Autónomo Local: Vixl, LiteLLM, Ollama y Servidores MCP"
description: "Documentación técnica del stack agéntico local sin suscripciones: interfaz Vixl, proxy LiteLLM para bypass de thinking en Qwen3, servidor Ollama y herramientas MCP"
tags: [vixl, litellm, ollama, qwen3-8b, mcp, autonomous-agent, local-ai, tool-calling]
created: 2026-11-27
updated: 2026-12-04
---

# Stack de Agente Autónomo Local: Vixl, LiteLLM, Ollama y Servidores MCP

## 1. Resumen Ejecutivo y Propósito
El objetivo del stack es transformar un modelo de lenguaje local (`qwen3:8b-8k` / `qwen3:8b-agent`) ejecutado en la GPU de la laptop en un **agente autónomo funcional** capaz de interactuar con el sistema de archivos, buscar en la web mediante DuckDuckGo y procesar imágenes mediante visión local, replicando las capacidades de entornos comerciales (*Antigravity*, *Claude Code*, *Cursor*) con **cero costo de suscripción y 100% de privacidad**.

### Arquitectura de Integración:
* **Vixl (Host MCP e Interfaz):** Actúa como IDE y orquestador de herramientas (`vixl.exe` con configuración en `~/.vix/` y `~/.vixl/`).
* **LiteLLM (Proxy Traductor):** Proxy local en Python (`litellm-env` en puerto 4000) que resuelve incompatibilidades de protocolo entre Vixl y Ollama, eliminando tokens de razonamiento (*thinking*) que bloquean el *tool use*.
* **Ollama (Motor de Inferencia GPU):** Servidor local (`http://127.0.0.1:11434/v1`) ejecutando variantes optimizadas de `qwen3` aceleradas por la NVIDIA RTX 4060.
* **Servidores MCP:** Herramientas estandarizadas bajo el Model Context Protocol para lectura de archivos, memoria persistente, búsqueda web y visión local.

```text
[ Usuario ]
    │
    ▼
[ Vixl (Host MCP) ] ─── (Peticiones OpenAI-compatible en puerto 4000) ──► [ LiteLLM (Proxy) ]
    │                                                                           │
    ├─► [ MCP: filesystem ]                                                     │ (Ollama think: false)
    ├─► [ MCP: web-search ]                                                     ▼
    ├─► [ MCP: memory ]                                                 [ Ollama (API /v1 en puerto 11434) ]
    └─► [ MCP: local-vision ] ◄── (Visión con qwen3-vl:8b-instruct) ──── [ qwen3:8b-agent (16K context) ]
```

---

## 2. Fase 1: Configuración Base de Vixl y Ollama

### 2.1. El Problema del Protocolo de Respuestas y `providers.json`
Vixl se comunica con los motores mediante una API compatible con OpenAI. No obstante, por defecto, Vixl intentaba invocar la **API de "Responses"**, no implementada en Ollama, produciendo el error crítico:
`unknown input item type: "item_reference"` al intentar encadenar llamadas a herramientas.

**Solución Implementada:**
Se creó el archivo `providers.json` forzando el dialecto clásico de *Chat Completions*:
* **Ruta de Configuración:** `C:\Users\lenin\.vix\providers.json`
* **Definición Clave:** `"wire_api": "chat"` con base URL `http://127.0.0.1:11434/v1`.

### 2.2. Ampliación de la Ventana de Contexto (`num_ctx`)
El modelo base `qwen3:8b-8k` venía limitado a 8,192 tokens. Este espacio resultaba insuficiente para alojar simultáneamente el prompt de sistema del agente, los esquemas JSON de las herramientas MCP y el historial de conversación.

**Solución Implementada:**
Se creó la variante especializada `qwen3:8b-agent` mediante un `Modelfile` en Ollama:
```dockerfile
FROM qwen3:8b-8k
PARAMETER num_ctx 16384
SYSTEM /no_think
```
*Comando de generación:* `ollama create qwen3:8b-agent -f Modelfile`

`SYSTEM /no_think` es una instrucción de prompt, no un control fiable del modo thinking. Ollama informa para esta variante que `think` admite `false` y `true`, con `true` como valor predeterminado; para desactivarlo en una petición se debe enviar `think: false`.

---

## 3. Fase 2: Integración de Herramientas MCP en Vixl

En el archivo `C:\Users\lenin\.vixl\mcp.json` se habilitaron cuatro servidores bajo el protocolo abierto Model Context Protocol:

1. **`filesystem` (Acceso a Archivos Locales):**
   * *Comando:* `npx -y @modelcontextprotocol/server-filesystem C:\Users\lenin\Documents`
   * *Función:* Lectura, edición y exploración del directorio de trabajo.
2. **`memory` (Memoria Persistente a Largo Plazo):**
   * *Comando:* `npx -y @modelcontextprotocol/server-memory`
   * *Función:* Grafo de conocimiento de entidades y relaciones para recordar contexto entre sesiones.
3. **`web-search` (Búsqueda Web Gratuita):**
   * *Comando:* `npx -y @zhafron/mcp-web-search`
   * *Función:* Búsquedas en internet en vivo mediante DuckDuckGo sin requerir API keys ni suscripciones.
4. **`local-vision` (Inspección Visual con VLM Local):**
   * *Comando:* `uvx --with fastmcp==2.12.2 mcp-local-vision`
   * *Variables de Entorno:* `VISION_MODEL=qwen3-vl:8b-instruct` y `VISION_OLLAMA_HOST=http://127.0.0.1:11434`
   * *Función:* Permite al agente analizar capturas de pantalla e imágenes locales enviándolas al modelo multimodal local.

---

## 4. Fase 3: Despliegue de LiteLLM Proxy para Control de "Thinking"

### 4.1. El Bucle Infinito del Modo de Pensamiento (Thinking Loop)
A pesar de la configuración inicial, `qwen3:8b-agent` se atascaba emitiendo cadenas de razonamiento en el campo `reasoning` interno sin ejecutar las llamadas a herramientas ni entregar respuestas finales. Esto ocurría porque Vixl no enviaba el parámetro requerido por Ollama para silenciar el modo de pensamiento en su endpoint `/v1`.

### 4.2. Aislamiento en Entorno Virtual Dedicado
Para prevenir conflictos de dependencias entre librerías (como el conflicto entre `gtts` y `huggingface-hub` por la versión de `click`), se creó un entorno virtual aislado en Windows:
* **Ubicación:** `C:\Users\lenin\Documents\AIDevelopment\ollama\qwen3-8b-8k\litellm-env`
* **Instalación:** `pip install "litellm[proxy]"`

### 4.3. Configuración del Proxy (`config.yaml`)
LiteLLM intercepta las peticiones de Vixl y pasa el control `think: false` que Ollama reconoce:

```yaml
model_list:
  - model_name: qwen3-agent-no-think
    litellm_params:
      model: openai/qwen3:8b-agent
      api_base: http://127.0.0.1:11434/v1
      api_key: "ollama"
      extra_body:
        think: false

litellm_settings:
  drop_params: true # Descarta parámetros de OpenAI no soportados por Ollama

general_settings:
  master_key: "os.environ/LITELLM_MASTER_KEY" # Clave de autorización local
```

`reasoning_effort: "none"` no debe usarse como sustituto de `think: false` para esta ruta local. `extra_body` introduce el campo Ollama en el cuerpo de `/v1/chat/completions`; en una respuesta textual simple se verificó contenido final sin un campo de razonamiento. En una prueba separada con `tool_calls`, Ollama todavía devolvió metadatos de razonamiento; no se debe asumir que `think: false` los elimina en todos los flujos agénticos.

### 4.4. Configuración en Vixl (`settings.json`)
* **Proveedor Custom:** `providers.custom.litellm`
* **Base URL:** `http://localhost:4000/v1`
* **API Key:** `os.environ/LITELLM_MASTER_KEY`
* **Model ID:** `qwen3-agent-no-think` (mapeado a roles de agente, orquestador y planificación).

---

## 5. Fase 4: Diagnóstico Empírico del Fallo de Visión y Resolución de Bloqueos

Las pruebas de depuración en vivo e inspección forense de la base de datos de Vixl (`vixl.sqlite`), LiteLLM y Ollama revelaron las causas exactas por las que la herramienta `analyze_local_image` provocaba que Vixl se quedara esperando o finalizara en blanco:

### 5.1. Causa Raíz 1: El Servidor MCP `local-vision` Nunca Arrancó (`uvx` Inexistente)
* En `C:\Users\lenin\.vixl\mcp.json`, el servidor `local-vision` estaba configurado con `command: "uvx"`.
* En el sistema operativo Windows 11 del host, el ejecutable `uvx.exe` **no está instalado ni existe en el PATH**.
* Por lo tanto, el proceso del servidor MCP falló de inmediato con error `ENOENT` y la herramienta `analyze_local_image` **nunca llegó a registrarse** en el catálogo de herramientas de Vixl.

### 5.2. Causa Raíz 2: Descarte Silencioso de Herramientas No Registradas en Vixl
* Al enviar el prompt solicitando explícitamente usar `analyze_local_image`, el modelo `qwen3:8b-agent` obedeció a través de LiteLLM y generó una llamada estructurada válida:
  `analyze_local_image({"image_path": "...", "question": "..."})` con `finish_reason: "tool_calls"`.
* Sin embargo, cuando la interfaz Vixl recibió este `tool_calls`, buscó en su registro interno y **no encontró ninguna función asociada** a `analyze_local_image`.
* Al carecer de un manejador válido, el motor de ejecución agéntica de Vixl abortó el ciclo de forma silenciosa (registrado en la tabla `chat_messages` con `parts_json: []` y `finish: "stop"`), dejando la interfaz visual colgada o vacía sin emitir advertencia al usuario.

### 5.3. Causa Raíz 3: Inviabilidad de Doble Modelo 8B en 8 GB de VRAM (Swapping y Timeouts)
* Se ejecutó una prueba de inferencia directa enviando la imagen en Base64 al endpoint `/api/generate` de Ollama con el modelo `qwen3-vl:8b-instruct`.
* **Resultado funcional:** El modelo respondió exitosamente con una descripción detallada y precisa de la geometría 3D y gradientes azules del logo.
* **Métricas de Rendimiento:**
  - Tiempo de inferencia: **54.90 segundos**.
  - Consumo de memoria VRAM: **6,535 MiB** de los 8,188 MiB disponibles en la NVIDIA GeForce RTX 4060.
* **El Cuello de Botella de Arquitectura:**
  - `qwen3:8b-agent` ocupa ~5,600 MiB de VRAM.
  - `qwen3-vl:8b-instruct` ocupa 6,535 MiB de VRAM.
  - Cargar ambos modelos simultáneamente requeriría >12 GB de VRAM, superando la capacidad física de 8 GB.
  - Como consecuencia, Ollama debe desalojar el agente a RAM de sistema, cargar el modelo de visión a GPU (15s), generar la respuesta (55s) y luego recargar el agente a GPU (15s). Este ciclo de swapping de ~85 segundos excede los límites de timeout estándar de Vixl y los clientes MCP (fijados habitualmente entre 30 y 60 segundos).

---

## 6. Resolución de Integración: FastMCP Nativo y Mecanismo `call_mcp_tool` en Vixl

Para sortear las limitaciones de `uvx` y registrar con éxito las herramientas en Vixl, se implementaron dos ajustes técnicos cruciales:

### 6.1. Creación del Servidor FastMCP Nativo en Python
Se implementó un script autocontenido en Python puro: `C:\Users\lenin\Documents\AIDevelopment\ollama\mcp-local-vision\server.py`:
* **Runtime:** Entorno virtual dedicado con `fastmcp==2.12.2` y `httpx`.
* **Configuración en Vixl (`Settings → MCP → local-vision`):**
  - **Transport:** `stdio`
  - **Command:** `C:\Users\lenin\Documents\AIDevelopment\ollama\qwen3-8b-8k\litellm-env\Scripts\python.exe`
  - **Args:** `C:\Users\lenin\Documents\AIDevelopment\ollama\mcp-local-vision\server.py`
  - **Variables de Entorno:** `VISION_MODEL=qwen3-vl:8b-instruct` y `VISION_OLLAMA_HOST=http://127.0.0.1:11434`.

### 6.2. Invocación Canónica en Vixl mediante `call_mcp_tool`
A diferencia de otros clientes MCP que aplanan las herramientas como funciones de primer nivel, **Vixl encapsula todos los servidores MCP externos bajo una única meta-herramienta nativa**: `call_mcp_tool`.
* **Firma de Invocación:**
  ```json
  {
    "serverId": "local-vision",
    "toolName": "analyze_local_image",
    "args": {
      "file_path": "C:\\Users\\lenin\\Documents\\Images\\Logos\\Microsoft_Azure.svg.png",
      "question": "Describe detalladamente el logo, incluyendo su forma, colores y cualquier texto visible."
    }
  }
  ```
* **Aprobación de Permisos en UI:** Toda herramienta MCP requiere autorización explícita del usuario en la interfaz visual de Vixl (`Allow once` o `Always Allow`).

---

## 7. Validación End-to-End y Diagnóstico de Alucinaciones Semánticas

Al ejecutar la invocación con `call_mcp_tool` y autorizar el permiso permanente ("Always Allow"), el flujo operó de principio a fin sin bloqueos ni errores de protocolo:
1. Vixl solicitó confirmación y ejecutó `call_mcp_tool`.
2. El servidor FastMCP en Python leyó el archivo local, codificó en Base64 e invocó Ollama (`qwen3-vl:8b-instruct`).
3. El modelo de visión respondió en ~50 segundos.
4. Vixl recibió la respuesta completa y la renderizó en la interfaz de chat.

### El Hallazgo Crítico: Alucinación Semántica de 8B
Aunque la detección visual de bajo nivel fue impecable (reconoció la letra "A", la forma 3D y los tonos azul marino y cian), el modelo concluyó erróneamente que era el logo de **Adobe**, asociando la "A" estilizada con software creativo en lugar de correlacionar el nombre del archivo (`Microsoft_Azure.svg.png`) y la paleta cromática de Azure. Solo rectificó tras ser confrontado por el usuario en el chat.

Para un análisis detallado sobre el impacto de esta alucinación en entornos autónomos no supervisados, consultar el artículo complementario:
👉 [Límites de Modelos VLM Locales (8B) y Riesgos en Harnesses Autónomos](../concepts/local-vlm-hallucinations-and-autonomous-harness-limits.md).

---

## 8. Soluciones y Arquitectura Recomendada para Visión Local

1. **Reemplazo de uvx por Python Nativo:** Crear un script FastMCP autocontenido ejecutado directamente por el entorno virtual de Python (`python.exe vision_server.py`) en lugar de depender de `uvx`.
2. **Uso de un VLM Ultraligero (2B en lugar de 8B):**
   - En lugar de `qwen3-vl:8b` (6.5 GB), utilizar modelos de visión compactos como **`moondream2`** (~1.8 GB VRAM) o **`minicpm-v`** (~2.5 GB VRAM).
   - Un modelo de 2 GB permite que coexista en memoria o se cargue en menos de 3 segundos, reduciendo el tiempo total de inferencia a menos de 8 segundos y evitando cualquier riesgo de timeout.
3. **Alternativa Multimodal Nativa:** Utilizar un único modelo unificado que sea multimodal y soporte tanto texto/herramientas como visión en un solo peso (ejemplo: `llama3.2-vision:11b` cuando haya más VRAM o quantizaciones reducidas).

---

## 9. Buenas Prácticas y Lecciones Aprendidas

1. **Ruta Real de Configuración de Vixl:** Vixl lee de forma primaria `C:\Users\lenin\.vix\` (sin 'l' final) para `providers.json`, mientras que las sesiones, LSPs y extensiones residen en `~/.vixl/`.
2. **Mínimo de Contexto para Agentes:** Los modelos de 8K tokens no son viables para agentes con múltiples herramientas MCP. Se requiere un mínimo de **16,384 tokens** (`num_ctx 16384`) para dar espacio a los esquemas JSON de las funciones.
3. **Gobierno del Razonamiento en Qwen3:** En Ollama, controlar el modo thinking con `think: false` en la petición API. Para el alias LiteLLM local se pasa mediante `extra_body`; `reasoning_effort: "none"` y `SYSTEM /no_think` no sustituyen ese control.
4. **Utilidad de los Proxies de Protocolo:** LiteLLM permite corregir diferencias de especificación entre interfaces agénticas y motores locales sin alterar el código fuente de ninguna de las herramientas.
5. **Verificación de Binarios en Windows:** Todo comando en `mcp.json` debe comprobarse previamente en la consola del sistema (`where.exe <comando>`) para garantizar que el runtime del host pueda invocarlo sin errores `ENOENT`.

## 10. Integración de Groq GPT-OSS en LiteLLM y Vixl

Cuando Vixl envía el historial de GPT-OSS a Groq, un mensaje previo del asistente puede incluir el campo interno `reasoning_content`. El endpoint de Groq no acepta ese campo de entrada. Si LiteLLM enruta el modelo mediante el adaptador genérico `openai/`, el campo puede llegar intacto al endpoint y producir un error 400 indicando que `messages[n].reasoning_content` no está soportado.

Configurar GPT-OSS con el proveedor nativo de LiteLLM para Groq:

```yaml
- model_name: groq-gpt-oss-120b
  litellm_params:
    model: groq/openai/gpt-oss-120b
    api_key: "os.environ/GROQ_API_KEY"
```

El adaptador nativo `groq/` normaliza los mensajes del asistente y elimina los campos internos de LiteLLM antes de reenviar el historial, manteniendo el soporte para herramientas. `drop_params: true` no sustituye esta transformación de mensajes. Guarda `GROQ_API_KEY` en el entorno del usuario de Windows, no como texto literal dentro de `config.yaml`, y reinicia LiteLLM tras cambiar la ruta del modelo.

Para comprobar la llamada a un modelo sin permisos elevados, consulta el espacio disponible con PowerShell y `System.IO.DriveInfo`:

```powershell
$drive = [System.IO.DriveInfo]::new('C:\')
[pscustomobject]@{
    FreeGB = [math]::Round($drive.AvailableFreeSpace / 1GB, 2)
    TotalGB = [math]::Round($drive.TotalSize / 1GB, 2)
}
```

`fsutil volume diskfree C:` puede devolver `Access is denied` si la terminal no está elevada; ese permiso es independiente de la configuración de Groq y el proxy. Durante el diagnóstico del 27 de noviembre de 2026, C: tenía 21.74 GB libres de 952.52 GB.

## 11. Límite TPM de Groq y fallback local

El error `Request too large ... tokens per minute (TPM): Limit 8000, Requested 8110` procede del límite de cuota de Groq, no de PowerShell, del sandbox ni de la conexión de los servidores MCP. En modo agente, la llamada posterior a una herramienta vuelve a incluir el historial, las instrucciones, los esquemas de herramientas y el resultado recibido; repetir la misma solicitud puede volver a superar el mismo umbral. Mantener los cuatro MCP conectados no implica que el sandbox del sistema operativo esté disponible.

Para evitar que un rechazo de Groq termine el turno, el proxy LiteLLM configura un fallback del alias remoto al modelo local de Ollama:

```yaml
litellm_settings:
  fallbacks:
    - groq-gpt-oss-120b: ["qwen3-agent-no-think"]
```

LiteLLM intenta `qwen3-agent-no-think` si falla `groq-gpt-oss-120b`; el fallback conserva el historial y las herramientas, pero ejecuta la inferencia en `qwen3:8b-agent` por Ollama local y su ventana configurada de 16K. La primera llamada puede tardar más mientras el modelo se carga en memoria. Si el proxy sigue devolviendo `No fallback was attempted`, comprobar que se reinició con este `config.yaml` y que la petición usa el alias `groq-gpt-oss-120b`.

Validación del 28 de noviembre de 2026: LiteLLM 1.111.0 cargó la configuración; salud y catálogo respondieron HTTP 200; una prueba de fallback simulada llegó al destino alternativo. `/api/show` confirma que Qwen tiene thinking habilitado por defecto. Con el modelo cargado, `think: false` respondió sin razonamiento tanto directamente por Ollama como a través del alias LiteLLM. La primera llamada en frío superó el timeout de 10 segundos; no se ejecutó una prueba real de extremo a extremo ante un 429 de Groq.

El fallback no evita que la petición inicial llegue al endpoint de Groq; para contenido confidencial, seleccionar directamente el alias local `qwen3-agent-no-think`. Un `SANDBOX_UNAVAILABLE` sigue siendo un problema independiente del permiso de ejecución de Vixl.

## 12. Selección de la variante Qwen y estado de carga

Para el agente local de Vixl, MCP y fallback de Groq, usar `qwen3:8b-agent` mediante el alias LiteLLM `qwen3-agent-no-think`. Esta variante está derivada del modelo local `qwen3:8b-8k` y se creó con contexto de 16,384 tokens, más apropiado para el prompt del agente y esquemas de herramientas. `qwen3:8b-8k` es la base de 8K y no es la opción recomendada para sesiones agénticas con varios MCP. Reservar `qwen3-vl:8b-instruct` para análisis de imágenes; no es el modelo general del agente y su carga simultánea con el 8B puede forzar intercambio de memoria en una GPU de 8 GB.

El comando `ollama run qwen3:8b-agent` se conecta directamente a Ollama y no pasa por LiteLLM ni hereda `extra_body: {think: false}`. Por eso mostró el flujo de pensamiento: `/api/show` confirma que el valor predeterminado del modelo es `think: true`. Para Vixl, seleccionar `qwen3-agent-no-think`; para una llamada directa al API, enviar `think: false` como documenta [Ollama Thinking](https://docs.ollama.com/capabilities/thinking). Aun así, una prueba de llamada a herramienta devolvió un campo de razonamiento junto con el `tool_call`, por lo que este parámetro no debe tratarse como garantía de ausencia de ese metadato en el camino de herramientas.

En la salida compartida, `ollama ps` mostró 16,384 de contexto y uso mixto CPU/GPU. Que una ejecución posterior muestre `ollama ps` vacío después de unos minutos es normal: indica que el modelo se descargó de memoria por inactividad, no que se eliminó. `ollama list` confirma los modelos instalados.

## 13. Turno de Groq GPT-OSS sin respuesta ni ejecución de herramienta

En el chat `New Agent` del 28 de noviembre, Vixl seleccionó `litellm::groq-gpt-oss-120b`. El registro local muestra un turno terminado normalmente (`finish=stop`, `reason=completed`) y una parte `reasoning`, pero ninguna parte de texto final ni evento `tool-run`. El uso registrado para la llamada principal fue 5,680 tokens de entrada y 532 de salida (374 de razonamiento y 158 de texto); no se registró un error HTTP 429. Por tanto, el fallback Groq→Qwen no se activó: LiteLLM solo aplica el fallback cuando la llamada primaria falla, no cuando el turno termina sin una acción utilizable.

Una sesión anterior de auditoría usó el mismo alias Groq y sí generó eventos `tool-run`; además, una prueba sintética independiente produjo un `tool_call` de Groq a través de LiteLLM. Esto confirma que el proveedor y el ejecutor pueden funcionar, pero no identifica por sí solo si la respuesta de este turno omitió la llamada o si Vixl descartó parte del contenido. El uso indicó 158 tokens de texto, mientras que el mensaje guardado en Vixl solo contiene la parte de razonamiento; sin el cuerpo bruto de esa respuesta no se puede atribuir definitivamente la pérdida al modelo o al adaptador de Vixl.

La corrección anterior del proveedor nativo `groq/` evita reenviar campos internos de razonamiento en el historial; no garantiza que cada turno emita una llamada a herramienta ni que Vixl renderice cualquier respuesta de GPT-OSS. La configuración `think: false` pertenece exclusivamente al alias Ollama y no afecta una conversación que en el selector use Groq. Después de este incidente, cambiar a `qwen3-agent-no-think` debe considerarse una prueba comparativa, no una solución confirmada: el mismo síntoma se reprodujo con ambos alias. `MCP 4/4` confirma conectividad MCP, no que se haya ejecutado PowerShell.

## 14. Reproducción del turno sin respuesta con Qwen y estado del proxy

El 28 de noviembre, alrededor de las 11:00, un chat nuevo seleccionó `litellm::qwen3-agent-no-think` y usó el mismo prompt de auditoría de 741 caracteres que el intento anterior con Groq. El registro de Vixl volvió a terminar normalmente, pero guardó solo una parte `reasoning` de 3,018 caracteres: no hay parte `text` ni evento `tool-run`. El uso de la llamada principal fue 5,680 tokens de entrada y 804 de salida (636 de razonamiento y 168 de texto); el total visible de Vixl incluye además la generación del título. No aparece un error del proveedor en el registro del turno.

El fingerprint del prompt coincide con el de la ejecución Groq fallida y con el de un turno anterior que sí produjo eventos `tool-run` en Vixl. Esto descarta un cambio del texto como explicación suficiente. La repetición con dos proveedores y la discrepancia entre `text_tokens` registrados y la ausencia de una parte de texto en Vixl apuntan a investigar el manejo/persistencia de la respuesta en la ruta Vixl↔LiteLLM; no prueban qué componente descartó el contenido ni si se emitió un `tool_call`.

Comprobaciones locales del mismo momento: el proceso LiteLLM seguía activo y escuchaba en el puerto 4000; `/health/liveliness` devolvió HTTP 200. Una consulta no autenticada a `/v1/models` devolvió HTTP 401, lo cual por sí solo no indica fallo del proxy. Ollama respondió HTTP 200 a `/api/version` (0.40.18) y `/api/ps` mostró `qwen3:8b-agent` cargado con contexto 16,384. No se encontraron archivos `*.log` en el directorio de configuración ni en las ubicaciones comunes consultadas; la configuración revisada tampoco declara logging a archivo o base de datos.

No se pudo leer el buffer visual de la terminal de LiteLLM porque esta sesión de Copilot corre desatendida y Computer Use está deshabilitado. Para separar el parser de Vixl de la salida del modelo, el siguiente diagnóstico requiere revisar esa terminal alrededor de la llamada y registrar, sin prompts ni claves, el `finish_reason`, el conteo de `tool_calls` y cualquier error/correlation ID. No activar logging bruto de solicitudes/respuestas: podría exponer prompts, datos locales o credenciales.

La evidencia, la matriz para distinguir fallos de proveedor/sandbox y la secuencia de diagnóstico están modularizadas en [Diagnóstico de turnos agénticos sin respuesta en Vixl](../concepts/vixl-agent-no-response-troubleshooting.md).

La autenticación de la sincronización con Gemini Notebook depende del contexto Windows/WSL que inicia el MCP; ver [Autenticación y sincronización de Gemini Notebook](./gemini-notebook-authentication.md).

---

## 15. Integración de Aider CLI en el Stack Local y Lecciones Aprendidas (2026-12-03)

Se integró **Aider CLI** (`aider 0.86.2` en WSL2) al stack local de inferencia (`Aider CLI / Vixl → LiteLLM Proxy :4000 → Ollama :11434`), con acceso opcional a los modelos en la nube configurados en LiteLLM (`groq-gpt-oss-120b`, `kimi-k3-pro-nvidia`, `nemotron-super-vl-nvidia`, `nemotron-lightning-nvidia`).

### Configuración validada en WSL2 para Aider CLI
```bash
export OPENAI_API_BASE="http://localhost:4000/v1"
export OPENAI_API_KEY="sk-litellm-local-1234"
aider --model openai/qwen3-agent-no-think --timeout 300
```

### Ajuste en `config.yaml` y script de arranque (`start-litellm.ps1`)
En `C:\Users\lenin\Documents\AIDevelopment\ollama\qwen3-8b-8k\config.yaml`, el alias `qwen3-agent-no-think` se actualizó para usar el proveedor nativo `ollama_chat/` y el modelo `qwen3:8b-8k`:

```yaml
  - model_name: qwen3-agent-no-think
    litellm_params:
      # Usa el proveedor nativo ollama_chat/ con qwen3:8b-8k (100% GPU) y think: false
      model: ollama_chat/qwen3:8b-8k
      api_base: http://127.0.0.1:11434
      think: false
```

Además, se creó `C:\Users\lenin\Documents\AIDevelopment\ollama\qwen3-8b-8k\start-litellm.ps1` para iniciar y validar LiteLLM en el puerto `4000` (cargando `.env` si existe, activando `LITELLM_DANGEROUSLY_PERMIT_WEAK_OR_UNSET_MASTER_KEY=true` cuando falta `LITELLM_MASTER_KEY`, y verificando `/health/liveliness` y `/v1/models`).

### 15.1. Lecciones Aprendidas
1. **Retiro de capa gratuita en Ollama Cloud:** `gemma4:cloud` devolvió `HTTP 402 Payment Required` y `glm-4.7:cloud`, `minimax-m2.1:cloud` y `minimax-m2:cloud` devolvieron `HTTP 410 Gone`. Se eliminaron los 4 modelos `:cloud` de Ollama local, se comentó `gemma4:cloud` y la llamada a `cuota_semanal_disponible()` en `ollama_mcp_server.py` (sin borrar código), y se actualizaron `GEMINI.md` y `AGENTS.md`.
2. **Arranque de Ollama desde rutas UNC de WSL:** `ollama app.exe` puede quedar colgado en la bandeja del sistema sin levantar `:11434` o fallar con `Unable to init instance` si se lanza desde `\\wsl.localhost\...`. Solución: iniciar `ollama.exe serve` con `-WorkingDirectory "C:\Users\lenin"`.
3. **`UnsafeMasterKeyError` en LiteLLM:** Las versiones actuales de LiteLLM rechazan arrancar si `LITELLM_MASTER_KEY` no está definida. Para desarrollo local sin romper la configuración de clientes como Vixl/Aider, se debe definir `LITELLM_DANGEROUSLY_PERMIT_WEAK_OR_UNSET_MASTER_KEY=true` (automatizado en `start-litellm.ps1`).
4. **CUDA OOM y spillover a CPU en GPU de 8 GB:** `qwen3:8b-agent` con `num_ctx = 16384` consume `7.8 GB` y provoca `CUDA error: out of memory` o derrame `20%/80% CPU/GPU` en la RTX 4060 (8 GB). Cambiar a `qwen3:8b-8k` (`num_ctx = 8192`, `6.2 GB`) mantiene el modelo **`100% GPU`** dejando `~1.9 GB` de VRAM libre.
5. **Bucle infinito de `THINKING` en Qwen3:** Usar `openai/qwen3:8b-agent` con `extra_body: { think: false }` y `drop_params: true` no desactivaba el pensamiento en `/v1/chat/completions`, provocando bucles infinitos. Usar el proveedor nativo `ollama_chat/qwen3:8b-8k` con `think: false` directo en `litellm_params` desactiva el pensamiento de forma efectiva (validado en Aider CLI: `651` tokens enviados, `14` recibidos, `0` bucles).

---

## 16. Gobernanza de Actualización de Modelos Ollama, Alineación `qwen3:8b-8k` (LiteLLM ↔ MCP) y Separación de Directorios (2026-12-04)

### 16.1. Clasificación y Actualización de Modelos Locales
Los 4 modelos locales registrados en Ollama (`C:\Users\lenin\.ollama\models\`) se dividen en dos categorías:
- **Modelos oficiales (registro remoto):** `qwen3:8b` y `qwen3-vl:8b-instruct`. Se actualizan directamente con `ollama pull <modelo>`.
- **Modelos derivados locales (`ollama create`):** `qwen3:8b-8k` (`Modelfile.8k`, `num_ctx 8192`) y `qwen3:8b-agent` (`Modelfile`, `SYSTEM /no_think`, `num_ctx 16384`). No existen en el registro remoto (`ollama pull` devuelve `file does not exist`) y deben recrearse con `ollama create` cada vez que se actualice la base `qwen3:8b`.

Se eliminó la dependencia en cadena (`qwen3:8b-agent` → `qwen3:8b-8k` → `qwen3:8b`) para que ambos derivados partan directamente de `FROM qwen3:8b` aprovechando la deduplicación por hash SHA-256 de blobs en Ollama (sin duplicar los `5.2 GB` en disco), y se automatizó el flujo en `C:\Users\lenin\Documents\AIDevelopment\ollama\qwen3-8b-8k\update-models.ps1`.

### 16.2. Alineación Óptima LiteLLM ↔ `ollama-local` MCP (`qwen3:8b-8k`)
Se detectó una desalineación entre LiteLLM (`config.yaml` ya usaba `ollama_chat/qwen3:8b-8k`) y `ollama_mcp_server.py` (`LOCAL_MODEL = "qwen3:8b-agent"`).
- **Decisión:** Unificar ambos puntos de entrada en **`qwen3:8b-8k`** (`num_ctx 8192`, `6.2 GB` VRAM, `100% GPU` en la RTX 4060 de `8 GB`, `~1.9 GB` VRAM libre).
- **Justificación:** Evita `CUDA error: out of memory` y derrames `20%/80% CPU/GPU` de `qwen3:8b-agent` (`16384` tokens), elimina la expulsión y recarga constante de modelos en VRAM (*thrashing*) cuando se alterna entre LiteLLM (Vixl/Aider) y `ollama-local` MCP (Antigravity IDE), y mantiene `think: false` por petición API. `qwen3:8b-agent` permanece disponible bajo demanda cuando se requiera explícitamente contexto de `16K`.

### 16.3. Separación de Directorios y Limpieza Operativa
- **Runtime Windows nativo vs. `xeon-nexus-sentinel` (WSL2):** Se decidió mantener `C:\Users\lenin\Documents\AIDevelopment\ollama\` en Windows nativo fuera de `xeon-nexus-sentinel`, ya que los servidores MCP, LiteLLM y `Modelfile` son infraestructura global multi-proyecto, corren en Python nativo de Windows (evitando penalización I/O 9P de `\\wsl.localhost\...` y dependencia de arranque de WSL2) y contienen entornos virtuales (`litellm-env/`).
- **Limpieza de carpeta anómala `%USERPROFILE%`:** Se eliminó el directorio literal `C:\Users\lenin\Documents\AIDevelopment\ollama\qwen3-8b-8k\%USERPROFILE%\.cache\codebase-memory-mcp\_config.db` (`12 KB`), generado como artefacto huérfano de una variable de entorno sin expandir.


================================================================================
# FILE: wiki/systems/local-services-control-panel.md
================================================================================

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


================================================================================
# FILE: wiki/systems/remote-admin-setup-scripts.md
================================================================================

---
type: system
title: "Scripts de preparación de acceso remoto para Windows y AlmaLinux"
description: "Auditoría y configuración explícita de Tailscale más OpenSSH para administrar la laptop y el HP ProLiant desde Android, con logs y firewall restringido"
tags: [remote-admin, tailscale, openssh, windows-11, almalinux-9, firewall, android]
created: 2026-11-30
updated: 2026-11-30
---

# Scripts de preparación de acceso remoto para Windows y AlmaLinux

## Alcance y límites

Estos scripts preparan el acceso de terminal por Tailscale y OpenSSH; no convierten el dashboard ni Cloud Relay en un plano de control, no ejecutan prompts, no instalan un agente de shell y no abren puertos en el router. Ambos funcionan en modo de solo lectura por defecto. El modo `--apply` o `-Apply` cambia servicios y firewall, y requiere datos explícitos del teléfono.

No se descargan paquetes automáticamente. Primero instala Tailscale desde su fuente oficial en Android, Windows y AlmaLinux, inicia sesión en la misma tailnet y verifica la identidad de cada dispositivo. En Windows, instala OpenSSH Server desde Características opcionales si aún no está presente. En el teléfono, conserva la clave privada en el almacén seguro del cliente SSH; no la copies al repositorio ni a logs.

Usa una cuenta SSH estándar ya existente, no `root` ni una cuenta administradora. Antes del viaje, configura y prueba autenticación por clave pública. El firewall no sustituye las ACL de Tailscale ni la autenticación SSH.

## Estado y enrolamiento del teléfono Android

Las capturas del 2026-11-30 muestran Android 15 con Tailscale 1.104.7: se aceptó el permiso del perfil VPN, se autenticó una cuenta y el dispositivo llegó a estado **Connected**. Esto confirma que el teléfono se incorporó a la tailnet; no prueba que la laptop o el servidor ya estén conectados ni que SSH funcione desde la red móvil. El correo, nodekey y dirección privada Tailscale visibles en las capturas se omiten de la Wiki.

En el teléfono:

1. Instala la app oficial [Tailscale para Android](https://play.google.com/store/apps/details?id=com.tailscale.ipn) y autentícate con la identidad que usarás en Windows y AlmaLinux.
2. Acepta el permiso de Android para crear la conexión VPN y confirma **Connected**.
3. Mantén **Exit node: None**. No hace falta enrutar todo el tráfico de Internet por casa para alcanzar los otros dispositivos de la tailnet.
4. Mantén **Allow LAN access** desactivado salvo que necesites acceder a otros equipos de la LAN doméstica que no estén en Tailscale.
5. La captura muestra Tailscale DNS activo. **Remote client logging** aparece habilitado; desactívalo después del diagnóstico salvo que necesites enviar registros a Tailscale con conocimiento de que son datos de diagnóstico.
6. Copia la IP Tailscale del teléfono solo al parámetro local `-PhoneTailscaleIp` o `--phone-ip` cuando apliques el firewall. No la guardes en Git, Wiki, capturas compartidas ni logs.

Guía oficial: [instalar Tailscale en Android](https://tailscale.com/docs/install/android). Revisa en la consola de administración de Tailscale que cada dispositivo esperado aparezca en la misma tailnet.

## Windows 11

Script: [`scripts/setup-remote-admin-windows.ps1`](../../scripts/setup-remote-admin-windows.ps1).

1. Descarga el instalador oficial desde [Tailscale para Windows](https://tailscale.com/download/windows), instálalo e inicia sesión en la misma tailnet que Android.
2. Confirma que el icono de Tailscale indique conexión y que la laptop aparezca en la consola de administración. No configures un exit node para este uso.
3. Instala **OpenSSH Server** desde **Configuración → Sistema → Características opcionales → Agregar una característica** si todavía no aparece. Crea/elige una cuenta local estándar y configura autenticación SSH con clave pública; no uses una cuenta administradora ni root.

Abre PowerShell como administrador desde la raíz del repositorio. La auditoría inicial no cambia servicios ni firewall:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\setup-remote-admin-windows.ps1
```

`-ExecutionPolicy Bypass` aplica solo al proceso lanzado; no cambia la política global del equipo. Si CHECK-ONLY confirma Tailscale activo y OpenSSH instalado, abre PowerShell **como administrador** y aplica la regla restringida a la IP Tailscale del Android y a una cuenta local estándar existente:

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\scripts\setup-remote-admin-windows.ps1 -Apply -PhoneTailscaleIp 100.x.x.x -SshUser usuario-estandar
```

El script comprueba Windows, OpenSSH Server, Tailscale, la cuenta local y el puerto TCP/22. En modo de aplicación habilita `sshd` al inicio, crea una regla TCP/22 limitada a la IP Tailscale del teléfono y deshabilita la regla amplia predeterminada `OpenSSH-Server-In-TCP` si existe. No instala características ni software. Revisa también otras reglas de firewall que pudieran permitir SSH sin esa restricción.

El log se escribe en `%LOCALAPPDATA%\Xeon-Nexus-Sentinel\logs\remote-admin-windows-<fecha>.log`. Para leer el último log:

```powershell
$log = Get-ChildItem "$env:LOCALAPPDATA\Xeon-Nexus-Sentinel\logs\remote-admin-windows-*.log" |
    Sort-Object LastWriteTime -Descending |
    Select-Object -First 1
Get-Content $log.FullName
```

### Resultado CHECK-ONLY en Windows 11 (2026-11-30, 13:05)

La ejecución desde PowerShell usando la ruta UNC de WSL terminó con `PASS=2`, `WARN=4`, `FAIL=0` y código de salida `0`. Se confirmaron Windows 11 Pro y privilegios de administrador. Las advertencias indican prerequisitos pendientes: no está instalado OpenSSH Server, Tailscale no fue detectado, no existe el servicio `sshd` y todavía no hay una conexión TCP local a `localhost:22`. El puerto cerrado es esperable antes de instalar y configurar SSH.

CHECK-ONLY no modificó servicios ni firewall. Instala OpenSSH Server desde Características opcionales, instala e inicia sesión en Tailscale y vuelve a ejecutar CHECK-ONLY. Solo después de validar una cuenta local estándar con clave pública procede con `-Apply`. Esta auditoría no demuestra conectividad desde Android ni desde Telcel.

Si la cuenta estándar necesita conectarse también desde la laptop u otro equipo de administración, incluye la IP de ese dispositivo en una política de firewall revisada; no amplíes el alcance a toda la red sin evaluar las ACL. Revisa además que no haya otras reglas de entrada que permitan TCP/22 de forma general.

## HP ProLiant con AlmaLinux 9

Script: [`server/scripts/setup-remote-admin-almalinux.sh`](../../server/scripts/setup-remote-admin-almalinux.sh).

AlmaLinux 9 deriva de RHEL y está cubierto por la guía de instalación de Tailscale para Linux. Este procedimiento usa el repositorio RPM estable para CentOS 9/RHEL 9 y limita la descarga del archivo del repositorio a 10 segundos:

```bash
sudo curl --fail --location --silent --show-error --max-time 10 \
  --output /etc/yum.repos.d/tailscale.repo \
  https://pkgs.tailscale.com/stable/centos/9/tailscale.repo
sudo dnf --setopt=timeout=10 --setopt=retries=0 install tailscale openssh-server
sudo systemctl enable --now tailscaled sshd
timeout 10s sudo tailscale up
timeout 5s tailscale status
timeout 5s tailscale ip -4
```

Completa el login que indique `tailscale up` con la misma identidad del teléfono. Si el comando alcanza su timeout, consulta `tailscale status` antes de repetirlo. La IP devuelta identifica el servidor dentro de la tailnet; mantenla fuera de archivos públicos, Wiki y logs. No uses `tailscale set --ssh` como sustituto del usuario limitado y la regla firewalld de este procedimiento.

Si el repositorio no está clonado en el HP, copia el script desde Windows por una sesión SSH ya validada o usa un medio local:

```powershell
scp .\server\scripts\setup-remote-admin-almalinux.sh usuario-estandar@IP-DEL-HP:/tmp/setup-remote-admin-almalinux.sh
```

Antes de restringir el firewall, crea una cuenta no-root, instala una clave SSH pública para ella y confirma que la configuración efectiva de `sshd` no permite login root por contraseña. La instalación previa de OpenSSH no configura esas políticas. Ejecuta primero la auditoría sin cambios:

```bash
sudo bash /tmp/setup-remote-admin-almalinux.sh --check-only
```

Para aplicar, usa la IP Tailscale del Android y una cuenta Linux no-root existente:

```bash
sudo bash /tmp/setup-remote-admin-almalinux.sh \
  --apply \
  --phone-ip 100.x.x.x \
  --ssh-user usuario-estandar \
  --confirm-firewall-lockdown
```

La confirmación es obligatoria porque el script puede retirar las reglas generales `ssh` y `22/tcp` de la zona firewalld seleccionada y reemplazarlas por una regla limitada a la IP `/32` del teléfono. Otros clientes de esa misma zona, incluida la laptop, podrían perder SSH; ejecuta el cambio en una consola local o con un canal de recuperación disponible y revisa las reglas directas y rich rules no administradas por el script. Si firewalld o Tailscale no están activos, el script aborta en vez de abrir un acceso alternativo.

El script habilita `tailscaled` y `sshd`, pero no ejecuta `tailscale up`, no instala RPM y no cambia `sshd_config`. Si el diagnóstico reporta acceso root o contraseñas, configura primero la autenticación segura de una cuenta no-root y revisa `PermitRootLogin`/`PasswordAuthentication`. Verifica y rota cualquier credencial histórica antes de habilitar SSH.

Como root, el log queda en `/var/log/xeon-sentinel/remote-admin-almalinux-<fecha>.log`; sin elevación, se guarda en `~/.local/state/xeon-sentinel/logs/`. Para leer el último log:

```bash
sudo bash -c 'log=$(ls -1t /var/log/xeon-sentinel/remote-admin-almalinux-*.log | head -n 1); cat "$log"'
```

## Pruebas de extremo a extremo desde Android

Cuando ambos nodos reporten Tailscale activo y SSH escuchando:

1. Apaga Wi-Fi en Android y habilita datos Telcel 5G.
2. Desde el cliente SSH, conéctate a la IP Tailscale de cada equipo con la cuenta estándar y su clave.
3. Acepta y verifica la huella de host por un canal confiable la primera vez.
4. Ejecuta `whoami` y `hostname`; confirma que el usuario no sea administrador/root.
5. Repite después de reiniciar Windows, el HP y el router. Confirma también que no se publicaron SSH, Cockpit ni RDP en la WAN.

Una auditoría local exitosa solo comprueba configuración y escucha local; no demuestra que Telcel, Tailscale ni las ACL permitan el acceso remoto. El estado **Connected** del Android solo prueba el teléfono. La prueba móvil y la ejecución sobre el HP físico siguen pendientes hasta que ambos nodos estén enrolados y se complete la prueba SSH desde Telcel.

### Revalidación local del 2026-11-30

- Windows 11 Pro (13:05): CHECK-ONLY terminó con PASS=1, WARN=4, FAIL=0. Tailscale y el servicio `sshd` no estaban disponibles; consultar la característica opcional OpenSSH requirió elevación. No se aplicaron cambios.
- Windows 11 Pro (14:57, tras instalar y conectar Tailscale): Se verificó en vivo el servicio `Tailscale` (`Running`), el binario `C:\Program Files\Tailscale\tailscale.exe` y el estado `BackendState=Running` (`SelfOnline=True`), detectando al nodo `android` en línea dentro de la misma tailnet (`Online=True`). El servicio `sshd` sigue sin instalarse (`NotInstalled`) y el HP ProLiant (AlmaLinux 9) aún no aparece enrolado en la tailnet. Se omiten correos, nodekeys e IPs privadas Tailscale.
- Ubuntu 20.04 en WSL: `bash -n` pasó y CHECK-ONLY terminó con PASS=0, WARN=7, FAIL=0 porque el sistema no es AlmaLinux 9 y no tiene los servicios/firewall esperados. Esto valida sintaxis y ejecución en WSL, no el HP.
- HP ProLiant AlmaLinux 9: no se ejecutó el script en el servidor físico en esta revalidación.

Los logs de ambas auditorías locales se leyeron. Repite CHECK-ONLY en los hosts correctos antes de usar `--apply`; el resultado de WSL nunca debe interpretarse como estado del HP.

## Límites operativos

- Los scripts no administran ni corrigen el estado de la batería CMOS, el UPS, la suspensión de Windows o el acceso fuera de banda a iLO.
- No habilitan Cockpit, escritorio remoto, TeamViewer, RustDesk, prompts del stack ni ejecución remota de comandos desde el dashboard.
- El script Linux elimina reglas generales de SSH solo de la zona elegida al aplicar; revisa todas las zonas y políticas de firewall si el servidor tiene otros clientes.
- No habilites SSH hasta rotar credenciales históricas, usar una cuenta no-root y probar autenticación por clave. No almacenes secretos en la Wiki ni en Git.
- El sistema Windows puede tener otras reglas de firewall para TCP/22; audítalas antes de viajar.
- Los logs registran comprobaciones y resultados, no contraseñas ni claves privadas.

Véase también [remote-admin-android-cloud-relay.md](./remote-admin-android-cloud-relay.md) para el análisis de arquitectura y los límites actuales del Relay.

## Fuentes oficiales de instalación

- [Tailscale para Windows](https://tailscale.com/docs/install/windows)
- [Tailscale para Linux (RHEL y derivados)](https://tailscale.com/docs/install/linux)
- [Repositorio RPM estable para CentOS 9](https://pkgs.tailscale.com/stable/centos/9/tailscale.repo)
- [Tailscale para Android](https://tailscale.com/docs/install/android)


================================================================================
# FILE: wiki/systems/remote-mcp-over-tailscale.md
================================================================================

---
title: "Servidores MCP remotos sobre Tailscale"
type: system
description: "Arquitectura para conectar VS Code Copilot a un endpoint MCP HTTP privado en una tailnet"
tags: [mcp, tailscale, vscode, copilot, remote-access, security]
created: 2026-11-30
updated: 2026-11-30
status: draft
---

# Servidores MCP remotos sobre Tailscale

## Evidencia y estado actual

Las capturas del 2026-11-30 muestran dos dispositivos conectados a la tailnet: Android y Windows 11. No muestran el HP/AlmaLinux ni un endpoint MCP. No se registran aquí el correo ni las direcciones Tailscale visibles.

La conexión a Tailscale crea conectividad IP privada entre dispositivos autorizados; no instala ni convierte un servidor MCP. El estado Connected no confirma que una aplicación escuche, que el firewall permita el puerto ni que VS Code pueda usar sus herramientas.

## Elegir el transporte MCP correcto

- **stdio:** VS Code inicia el proceso MCP localmente y se comunica por entrada/salida estándar. No escucha un puerto TCP y no puede hacerse accesible con `tailscale serve` por sí solo.
- **HTTP remoto:** el MCP server implementa un endpoint HTTP compatible con MCP, preferentemente Streamable HTTP. VS Code puede conectarse a una URL de servidor remoto.
- **Puente stdio a HTTP:** requiere un proxy/adapter separado. No es una función de Tailscale; antes de usarlo hay que revisar quién mantiene el puente, su autenticación y qué herramientas expone.

Tailscale Serve es un reverse proxy privado para publicar un servicio HTTP local dentro de la tailnet, con HTTPS. No implementa el protocolo MCP ni transforma stdio en HTTP. **Tailscale Funnel no es apropiado** para este caso porque expone el servicio a Internet.

## Diseño recomendado para Windows o AlmaLinux

1. Instala y conecta Tailscale en el equipo que ejecutará el MCP server. Las capturas actuales no prueban que AlmaLinux esté enrolado.
2. Usa un MCP server que implemente HTTP compatible y escucha solo en loopback, por ejemplo `127.0.0.1:3000`; el puerto y la ruta dependen del servidor real.
3. En el mismo equipo, publica ese servicio de forma privada con Tailscale Serve. Ejemplo conceptual, solo después de instalar y configurar el MCP HTTP server:

   ```bash
   sudo tailscale serve --https=443 http://127.0.0.1:3000
   ```

   En Windows ejecuta Tailscale Serve desde una consola elevada según la instalación. Comprueba el estado con `tailscale serve status`. El endpoint público dentro de la tailnet tendrá un nombre HTTPS de Tailscale; usa la ruta MCP que documente el servidor, no supongas que siempre es `/mcp`.
4. Aplica una política Tailscale de mínimo privilegio para que solo los clientes previstos lleguen al host y puerto del servicio. Conserva además autenticación y autorización a nivel de aplicación si las herramientas permiten leer o cambiar archivos, administrar sistemas o ejecutar acciones.
5. En VS Code, agrega el endpoint como MCP remoto HTTP mediante **Chat: Open Customizations → MCP Servers → Add Server → HTTP**. Alternativamente, la configuración nativa de Copilot usa un archivo personal `~/.copilot/mcp-config.json` o `.mcp.json` en la raíz del workspace. No copies el formato heredado `.vscode/mcp.json`/`servers` para una configuración nueva de Copilot.

Ejemplo de forma para la configuración nativa; sustituye el host y la ruta por los datos reales del servicio. No contiene credenciales:

```json
{
  "mcpServers": {
    "xeonRemote": {
      "type": "http",
      "url": "https://<magicdns-fqdn>/<ruta-mcp>",
      "tools": ["<herramienta-de-solo-lectura>"]
    }
  }
}
```

La configuración **Copilot Global** es personal al host donde se ejecuta el harness; no se sincroniza automáticamente con otra computadora ni se reenvía a una sesión remota. Configura el MCP en el entorno de ejecución que realmente use VS Code/Copilot.

## Qué significa para Android

La app Tailscale del Android permite que el teléfono llegue a servicios privados permitidos por la tailnet; no convierte el teléfono en un cliente MCP ni inicia llamadas de herramientas desde Copilot. El dashboard del proyecto ahora incorpora una consola de prompts para el agente local de Ollama por Tailscale Serve. Esa ruta es inferencia de texto, no MCP y no ejecuta shell. El agente debe configurarse en el nodo que ejecuta Ollama antes de que la consola funcione; la implementación en el repositorio aún no demuestra conectividad desde el teléfono.

Si el MCP solo es necesario para una sesión de desarrollo en VS Code, es más simple mantener el servidor stdio en el mismo entorno donde corre el harness. Reserva el endpoint HTTP por Tailscale para el caso real de acceso entre hosts.

## Validación antes de usar

- Verifica que Windows y el host MCP aparecen conectados en la misma tailnet y que la política permite solo el acceso requerido.
- Comprueba `tailscale serve status` en el host, que el servicio responda en loopback y que la URL HTTPS resuelva desde Windows.
- En VS Code, usa una llamada MCP de solo lectura y revisa que aparezca el tool call del servidor correcto. Una respuesta plausible sin llamada de herramienta no confirma conectividad.
- No habilites Funnel, no abras el puerto del router y no publiques el listener MCP en `0.0.0.0` sin una necesidad y controles revisados.
- No hay una prueba de MCP ejecutada en esta tarea; el análisis de capturas confirma solo la conectividad de Android y Windows en Tailscale.

## Fuentes oficiales

- [Tailscale Serve](https://tailscale.com/docs/reference/tailscale-cli/serve)
- [Control de acceso de Tailscale](https://tailscale.com/docs/features/access-control)
- [Agregar y usar servidores MCP en VS Code](https://code.visualstudio.com/docs/agent-customization/mcp-servers)
- [Referencia de configuración MCP de Copilot](https://code.visualstudio.com/docs/agents/reference/mcp-configuration)

Véase también [remote-prompt-dispatch.md](./remote-prompt-dispatch.md) para el flujo separado de inferencia remota desde el dashboard.


================================================================================
# FILE: wiki/systems/passive-income-bandwidth-sharing.md
================================================================================

---
type: system
title: "Ingresos Pasivos por Ancho de Banda (PacketStream + EarnApp) y Monitoreo Remoto"
description: "Stack Docker Compose de compartición de ancho de banda, estado operativo y diseño de monitoreo remoto de contenedores y ganancias en el dashboard Next.js"
tags: [passive-income, packetstream, earnapp, docker, depin, monitoring, nextjs, cloud-relay]
created: 2026-12-19
updated: 2026-12-19
status: stable
stale_after: 2027-06-19
sources:
  - resource: passive-income/README.md
    title: README operativo del directorio passive-income
  - resource: passive-income/docker-compose.yml
    title: Definición de servicios
---

# Ingresos Pasivos por Ancho de Banda

> Guía operativa detallada (comandos, variables, diagnóstico): [passive-income/README.md](../../passive-income/README.md).

## 1. Estado actual (2026-12-19)

| Servicio | Imagen | Estado | RAM | Persistencia |
| :--- | :--- | :--- | :--- | :--- |
| `packetstream` | `packetstream/psclient:latest` | ✅ En ejecución, generando ingresos | 128 MB | Ninguna |
| `earnapp` | `fazalfarhan01/earnapp:lite` | ✅ En ejecución, generando ingresos | 128 MB | `./earnapp-data:/etc/earnapp` |
| `pawns` | `iproyal/pawns-cli:latest` | 💤 Comentado (opcional) | 128 MB | — |
| `myst` | `mysteriumnetwork/myst:latest` | 💤 Comentado; ver [mystnodes-deployment.md](../raw/mystnodes-deployment.md) | 256 MB | `./mysterium-data` |

- Credenciales en `passive-income/.env` (ignorado por Git): `DEVICE_NAME`, `PACKETSTREAM_CID`, `EARNAPP_UUID` (y `PAWNS_*` si se activa Pawns).
- `earnapp-data/` contiene la identidad del dispositivo y **no debe versionarse** (añadir al `.gitignore` si aparece como no rastreado).
- Regla Multi-ISP: cada IP residencial cuenta una sola vez; ver [dual-wan-and-repeater-network-topology.md](dual-wan-and-repeater-network-topology.md).

## 2. Hecho clave: no existe API oficial de ganancias

| Plataforma | Salud del contenedor | Ganancias |
| :--- | :--- | :--- |
| PacketStream | Docker (`docker inspect` / `docker stats`) | Sin API pública para "packeters"; el panel web usa llamadas internas con sesión. La API Reseller no aplica a quien vende ancho de banda. |
| EarnApp | Docker + `earnapp status` | Sin API pública; el panel usa cookies de sesión (`oauth-refresh-token`) y existen wrappers no oficiales. |

Consecuencia: el estado de los **contenedores** se puede monitorear de forma robusta y automática; las **ganancias** solo con métodos frágiles o manuales.

## 3. Arquitectura de monitoreo remoto

### 3.0 Implementación actual (Fase 1, 2026-12-19)

> [!IMPORTANT]
> El dashboard es un export estático (`output: 'export'`) en GitHub Pages: **no admite rutas `app/api/*/route.ts`** de Next.js. El endpoint se implementó en el Cloud Relay (FastAPI), consistente con el resto de la telemetría.

```text
telemetry-watcher (Docker, passive-income/watcher.py)
   └─ POST /api/metrics  (Authorization: Bearer METRICS_API_TOKEN) → Cloud Relay (RAM, 1 muestra por dispositivo)
                                                                      └─ GET /api/metrics (JWT) → TrafficPanel.tsx (refresco 10 s)
```

| Pieza | Archivo |
| :--- | :--- |
| Recolector (cada `INTERVAL_SEC`=60 s; estado vía `/containers/{n}/json`, tráfico RX/TX vía `/stats`) | `passive-income/watcher.py` |
| Servicio `telemetry-watcher` (`python:3.12-alpine`, 32 MB, `docker.sock` solo lectura) | `passive-income/docker-compose.yml` |
| Endpoints `POST/GET /api/metrics`, `DeviceMetricsStore` | `cloud-relay/app/main.py`, `cloud-relay/app/store.py` |
| Cliente `fetchContainerMetrics` | `dashboard/src/lib/api.ts` |
| Panel visual (RX/TX en MB, estado, "SIN SEÑAL" tras 5 min) | `dashboard/src/components/TrafficPanel.tsx` (insertado en `page.tsx`) |

Variables: `METRICS_API_URL`, `METRICS_API_TOKEN` (watcher, en `passive-income/.env`) y `METRICS_API_TOKEN` (relay; declarada en `render.yaml` con `generateValue`, **debe copiarse al `.env` del watcher**). Sin esa variable el relay responde 503 al ingerir.

Decisiones de seguridad frente al diseño inicial propuesto:
- `GET /api/metrics` exige JWT (el borrador era público).
- Comparación del token con `hmac.compare_digest`; carga validada con Pydantic y límite de 20 dispositivos.
- Aviso: montar `docker.sock` incluso como `:ro` otorga control efectivo de Docker al contenedor; usar solo imagen oficial y código propio montado en solo lectura.
- Los contadores RX/TX son acumulados desde el arranque del contenedor (se reinician al recrearlo). **Resuelto (2026-12-19):** el watcher calcula `rx_today`/`tx_today` por deltas (detecta recreación del contenedor cuando el contador baja), con día local `DAY_UTC_OFFSET_HOURS=-6` y estado persistido en `passive-income/watcher-state/state.json` (volumen, ignorado por Git). Primera muestra tras crear el estado = línea base (0 MB).

### 3.0.2 Decisión sobre ganancias (2026-12-19)

**Vía C elegida: solo tráfico.** No se automatizan saldos de PacketStream/EarnApp (sin API pública; evita tokens de sesión y riesgo de TOS). El tráfico compartido diario (`rx_today`/`tx_today`) actúa como indicador de actividad; los saldos se consultan en `packetstream.io/dashboard` y `earnapp.com/dashboard`. Las secciones 3.2 (vías A/B) quedan como referencia histórica.

**Prueba local (2026-12-19):** relay en `:8000` + `docker compose up -d telemetry-watcher` → `[OK 200]`, `GET /api/metrics` con JWT devolvió `packetstream` y `earnapp` en `running` con RX/TX; sin token → 401. `tsc --noEmit` sin errores. En producción falta redeploy del relay en Render y apuntar `METRICS_API_URL` a `https://xeon-nexus-cloud-relay.onrender.com/api/metrics`.

### 3.0.3 Persistencia histórica en Supabase (2026-12-19)

- **Proyecto Supabase:** `xeon-nexus-sentinel` (`rjnjdkkwsoxhgievxnjn`, `us-east-2`, Postgres 17.12).
- **Migraciones en Git:** `supabase/migrations/20261219160600_init_telemetry_aggregates.sql` y `supabase/migrations/20261219160643_revoke_rls_auto_enable_public_exec.sql`.
- **Tablas (solo agregados para caber en 500 MB Free):**
  - `public.container_traffic_daily` — PK `(day, device, container)`, índice `(device, day desc)`.
  - `public.server_telemetry_hourly` — PK `(hour_bucket, node_name)`, índice `(node_name, hour_bucket desc)`.
- **Seguridad:** RLS activo, `revoke all` para `public, anon, authenticated`, `grant select, insert, update` solo a `service_role`. Se revocó `EXECUTE` público sobre `public.rls_auto_enable()`. Security Advisor: `0 WARN`.
- **Integración Cloud Relay (`cloud-relay/app/supabase_client.py`):** cliente REST stdlib (sin `supabase-py`), throttling cada `SUPABASE_SYNC_INTERVAL_SEC` (default `300` s) y soporte para `sb_secret_...` (solo header `apikey`, sin `Authorization: Bearer`) y legacy JWT `service_role`. Variables requeridas en Render: `SUPABASE_URL`, `SUPABASE_SECRET_KEY` (o `SUPABASE_SERVICE_ROLE_KEY`).
- **Dashboard (`TrafficPanel.tsx`):** tabla compacta de últimos 7 días vía `GET /api/metrics/history?days=7` (refresco cada 5 min).

### 3.0.4 Optimización multi-nodo e integración MystNodes (A+B+C, 2026-12-19)

- **Multi-nodo + hidratación + `/api/snapshot` (A):** `TelemetryStore` almacena por `node_name` (máx. 20); Render hidrata últimos estados de `container_traffic_daily`, `myst_node_daily` y `server_telemetry_hourly` al iniciar; `GET /api/snapshot` consolida nodos + dispositivos + `online`/`age_seconds` en 1 sola llamada (con `GZipMiddleware` y `Cache-Control`). Se eliminó la plantilla ficticia de 24 GB / 8 cores.
- **MystNodes vía TequilAPI (B):** `watcher.py` consulta `MYST_API_URL` (`http://host.docker.internal:4050` con header `Host: 127.0.0.1:4050` para pasar la protección anti-DNS-rebinding de Mysterium, y Basic Auth opcional vía `MYST_AUTH_USER`/`MYST_AUTH_PASS`). Extrae salud, versión, uptime, servicios, `monitoring_status`, `earnings_total_myst`, `earnings_claimable_myst`, `earnings_30d_myst`, `sessions_count_30d` y bytes 30d **sin exponer nunca direcciones `0x` ni `channel_address`**. Persistido en `public.myst_node_daily` (`20261219163332_add_myst_node_daily.sql`, RLS solo `service_role`).
- **Intervalos optimizados (C):**
  - `watcher.py`: revisa estado local cada `30 s` (`CHECK_INTERVAL_SEC`), envía `POST` inmediato ante cambio de estado o cada `120 s` (`INTERVAL_SEC`).
  - `server/daemon/config.yaml` (AlmaLinux 9): `interval_seconds: 30` (baja de 17,280 → 2,880 POST/día).
  - Dashboard (`page.tsx` + `TrafficPanel.tsx`): 1 solo polling a `/api/snapshot` cada `20 s`, **pausado cuando `document.hidden`**, selector de nodo si hay > 1 nodo y refresco del histórico Supabase cada `5 min` solo en pestaña visible.

### 3.0.1 Diseño original (referencia)

Reutiliza el pipeline existente (ver [almalinux-daemon.md](almalinux-daemon.md), [cloud-relay-api.md](cloud-relay-api.md), [nextjs-dashboard.md](nextjs-dashboard.md)); no requiere servicios nuevos.

```text
[Host con Docker]                     [Cloud Relay]              [Dashboard Next.js]
 collector.py (daemon)  --POST-->  /api/telemetry   <--GET--  PassiveIncome.tsx
  + docker_status()     X-Server-Token  (RAM)         Bearer JWT   (GitHub Pages)
  + earnings.json (cache)
```

### 3.1 Fase 1 — Estado de contenedores (automático, recomendado)

1. En el host que ejecuta los contenedores, el daemon agrega un bloque `passive_income.containers` al payload existente, consultando Docker con timeout corto (≤ 5 s):
   - `docker inspect -f '{{.State.Status}} {{.State.Health}} {{.State.StartedAt}} {{.RestartCount}}' packetstream earnapp`
   - `docker stats --no-stream --format '{{json .}}' packetstream earnapp` (CPU %, RAM, red RX/TX).
2. El usuario del daemon requiere pertenecer al grupo `docker` (o acceso de solo lectura al socket); no montar `docker.sock` en contenedores públicos.
3. Si el daemon corre en AlmaLinux (HP ProLiant) y los contenedores en la laptop Windows/WSL2, ejecutar un segundo daemon/colector en la laptop con `node_name` distinto, o bien mover el stack al HP.

Esquema JSON propuesto (extensión compatible; el relay acepta cualquier `Dict`):

```json
{
  "passive_income": {
    "containers": [
      {"name": "packetstream", "status": "running", "restarts": 0,
       "cpu_percent": 0.4, "mem_mb": 38, "net_rx_mb": 1240, "net_tx_mb": 980, "uptime_s": 86400},
      {"name": "earnapp", "status": "running", "restarts": 0,
       "cpu_percent": 0.6, "mem_mb": 71, "net_rx_mb": 2100, "net_tx_mb": 1800, "uptime_s": 86400}
    ],
    "earnings": {
      "updated_at": "2026-12-19T15:00:00Z",
      "packetstream": {"balance_usd": 0.0, "source": "manual"},
      "earnapp": {"balance_usd": 0.0, "source": "manual"}
    }
  }
}
```

### 3.2 Fase 2 — Ganancias (elegir una vía)

| Vía | Fiabilidad | Riesgo | Notas |
| :--- | :--- | :--- | :--- |
| **A. Manual / semiautomática** (`earnings.json` actualizado por el usuario o por un script que lee el correo/panel) | Alta | Bajo | Recomendada para empezar; el daemon solo lee el archivo. |
| **B. Colector no oficial** (wrapper tipo `pyEarnapp` con token de sesión; scraping autenticado de PacketStream) | Baja (cambia sin aviso) | Medio: puede violar los TOS; el token de sesión equivale a una credencial | Ejecutar **solo en el servidor**, token en variable de entorno (`chmod 600`), nunca en el repo ni en el frontend; ejecución ≤ 1 vez/hora con timeout de 10 s. |
| **C. Alertas sin cifras** | Alta | Bajo | Mostrar solo salud del contenedor y tráfico compartido (GB) como proxy de ingresos. |

Los tokens de B nunca deben llegar al dashboard estático ni al Cloud Relay; el relay solo recibe cifras ya calculadas.

### 3.3 Persistencia del historial

El Cloud Relay guarda un buffer volátil de 100 muestras (`deque`), insuficiente para curvas diarias. Para el histórico de ganancias:

- Guardar en el host una instantánea diaria en JSONL (`passive-income/.metrics/earnings.jsonl`, ya cubierto por `.metrics/` en `.gitignore` si se ubica en la raíz del repo) y reenviar siempre el último valor al relay.
- Alternativa: exponer el histórico a través del daemon únicamente por Tailscale (ver [remote-admin-android-cloud-relay.md](remote-admin-android-cloud-relay.md)).

### 3.4 Dashboard Next.js

Añadir `dashboard/src/components/PassiveIncome.tsx` siguiendo el patrón de `MiningStatus.tsx`:

- Lee `GET /api/telemetry/latest` (ya autenticado con JWT vía `lib/api.ts`) y extrae `passive_income`.
- Tarjeta por servicio: estado (✅ running / ❌ exited), reinicios, CPU/RAM, tráfico RX/TX, saldo y hora de última actualización.
- Alerta visual si `status != running`, `restarts` aumenta o `earnings.updated_at` supera 48 h.
- Renderizar con tolerancia a ausencia del bloque (`passive_income` opcional) para no romper el panel actual.

### 3.5 Acceso directo sin código (alternativa inmediata)

- Paneles oficiales: `packetstream.io/dashboard` y `earnapp.com/dashboard` (desde el celular).
- Docker remoto por Tailscale + SSH: `docker ps`, `docker logs -f earnapp` (ver [remote-admin-setup-scripts.md](remote-admin-setup-scripts.md)).

## 4. Seguridad

- Cero secretos en Git: `.env`, `earnapp-data/` y cualquier token de sesión quedan fuera del VCS.
- Rotar el token de sesión si se usa la vía B y se sospecha filtración.
- Verificar los TOS de cada plataforma antes de automatizar el acceso al panel.

## 5. Siguientes pasos

1. Implementar `docker_status()` en `server/daemon/collector.py` (Fase 1).
2. Crear `PassiveIncome.tsx` y enlazarlo en `dashboard/src/app/page.tsx`.
3. Decidir vía A, B o C para ganancias y registrar la decisión en `wiki/log.md`.


================================================================================
# FILE: wiki/systems/hybrid-cloud-inference-nvidia-nim.md
================================================================================

# Inferencia Híbrida en la Nube con NVIDIA NIM, LiteLLM y Vixl IDE

---
title: Inferencia Híbrida en la Nube con NVIDIA NIM, LiteLLM y Vixl IDE
type: system
tags: [cloud-ai, nvidia-nim, litellm, vixl, moonshot-kimi, nemotron, mcp, hybrid-stack]
created: 2026-11-27
updated: 2026-11-27
status: stable
---

## 1. Resumen Ejecutivo

Para superar las barreras de memoria VRAM (límite de 8 GB en la GPU NVIDIA RTX 4060) y eliminar las alucinaciones semánticas presentes en modelos locales compactos de 8B, se diseñó e implementó una **arquitectura de inferencia híbrida**.

Esta solución unifica el motor local **Ollama** con el catálogo empresarial gratuito de **NVIDIA NIM (`build.nvidia.com`)** mediante **LiteLLM Proxy** actuando como bus central en el puerto `4000`. La interfaz **Vixl IDE** interactúa de manera transparente con ambos mundos, permitiendo alternar entre privacidad total offline y modelos de frontera en la nube (>100B, 1M de ventana de contexto y VLM nativo) manteniendo la ejecución de herramientas locales mediante **Model Context Protocol (MCP)**.

---

## 2. Topología de la Arquitectura Híbrida

```text
                               ┌────────────────────────────────────────────────────────┐
                               │                    Vixl IDE (Host)                     │
                               │  - Selector de Modelos en Chat (providers.json)        │
                               │  - Servidores MCP locales (filesystem, memory, vision) │
                               └──────────────────────────┬─────────────────────────────┘
                                                          │ HTTP (Chat Completions)
                                                          ▼
                               ┌────────────────────────────────────────────────────────┐
                               │             LiteLLM Proxy (Puerto 4000)                │
                               │           C:\...\litellm-env\config.yaml               │
                               └──────┬───────────────────────────────────┬─────────────┘
                                      │                                   │
                                      ▼                                   ▼
                         [ Ollama Local (11434) ]               [ NVIDIA NIM API Cloud ]
                           - qwen3:8b-agent                       https://integrate.api.nvidia.com/v1
                           - qwen3-vl:8b                          - moonshotai/kimi-k3.1-pro (1M ctx)
                           (100% Privado / Offline)               - nvidia/nemotron-3.5-super-vl-120b
                                                                  - nvidia/nemotron-3.5-lightning-30b
                                                                  (0 GB VRAM local / 40 RPM gratis)
```

---

## 3. Catálogo de Modelos Integrados vía NVIDIA NIM

Al consultar el endpoint `https://integrate.api.nvidia.com/v1/models` con la clave personal `nvapi-...`, se seleccionaron los siguientes modelos de alto rendimiento para el entorno de desarrollo:

1. **`moonshotai/kimi-k3.1-pro` (Kimi K3 Pro):**
   - **Ventana de Contexto:** 1,048,576 tokens (1M tokens).
   - **Capacidades:** Visión multimodal (VLM), soporte nativo de llamadas a herramientas (`tools: true`) y modo de razonamiento estructurado (`thinking: true`).
   - **Caso de uso principal:** Análisis de bases de código completas, lectura de documentos masivos y resolución de problemas arquitectónicos complejos.

2. **`nvidia/nemotron-3.5-super-vl-120b-a12b` (Nemotron Super VL):**
   - **Tamaño:** 120B de parámetros.
   - **Capacidades:** Visión de alta fidelidad, comprensión espacial de capturas de pantalla, diagramas y diseño de interfaces.
   - **Caso de uso principal:** Sustitución de modelos VLM locales de 8B para eliminar alucinaciones en inspección visual sin saturar la VRAM local.

3. **`nvidia/nemotron-3.5-lightning-30b-a3b` (Nemotron Lightning):**
   - **Tamaño:** 30B de parámetros.
   - **Capacidades:** Optimizado para latencia ultrabaja y generación rápida de código.
   - **Caso de uso principal:** Autocompletado, formateo, refactorización y docstrings interactivos.

---

## 4. Implementación y Configuración del Stack

### 4.1. Configuración de LiteLLM (`config.yaml`)
El archivo `C:\Users\lenin\Documents\AIDevelopment\ollama\qwen3-8b-8k\config.yaml` mapea los identificadores amigables hacia los endpoints correspondientes:

```yaml
model_list:
  # Inferencia Local (Ollama)
  - model_name: qwen3-agent-no-think
    litellm_params:
      model: openai/qwen3:8b-agent
      api_base: http://127.0.0.1:11434/v1
      api_key: "ollama"
      reasoning_effort: "none"

  # Inferencia en la Nube (NVIDIA NIM)
  - model_name: kimi-k3-pro-nvidia
    litellm_params:
      model: openai/moonshotai/kimi-k3.1-pro
      api_base: https://integrate.api.nvidia.com/v1
      api_key: "os.environ/NVIDIA_API_KEY"

  - model_name: nemotron-super-vl-nvidia
    litellm_params:
      model: openai/nvidia/nemotron-3.5-super-vl-120b-a12b
      api_base: https://integrate.api.nvidia.com/v1
      api_key: "os.environ/NVIDIA_API_KEY"

  - model_name: nemotron-lightning-nvidia
    litellm_params:
      model: openai/nvidia/nemotron-3.5-lightning-30b-a3b
      api_base: https://integrate.api.nvidia.com/v1
      api_key: "os.environ/NVIDIA_API_KEY"

litellm_settings:
  drop_params: true

general_settings:
  master_key: "os.environ/LITELLM_MASTER_KEY"
```

### 4.2. Registro en Vixl IDE (`providers.json`)
Tanto en `C:\Users\lenin\.vix\providers.json` como en `C:\Users\lenin\.vixl\providers.json`, el proveedor LiteLLM expone la lista completa:

```json
{
  "providers": {
    "litellm": {
      "name": "LiteLLM Proxy",
      "base_url": "http://localhost:4000/v1",
      "wire_api": "chat",
      "models": [
        "qwen3-agent-no-think",
        "kimi-k3-pro-nvidia",
        "nemotron-super-vl-nvidia",
        "nemotron-lightning-nvidia"
      ]
    }
  }
}
```

---

## 5. Desacoplamiento de Inferencia y Ejecución de Herramientas (MCP)

Uno de los mayores beneficios de esta topología es la separación entre el procesamiento del lenguaje y la ejecución en el sistema de archivos:
1. El usuario envía una consulta solicitando leer o editar un archivo local mientras está seleccionado `kimi-k3-pro-nvidia`.
2. El prompt viaja a la nube de NVIDIA donde el modelo de 1M de contexto determina que requiere ejecutar `call_mcp_tool`.
3. Vixl recibe la instrucción en su entorno anfitrión (Windows 11 / WSL2), solicita permiso interactivo (*"Always Allow"*) y corre la herramienta en local (`filesystem`, `memory`, `local-vision`).
4. El resultado se reinyecta al modelo en la nube para generar el análisis final.

Esto permite que un modelo de frontera de 120B o 1M de contexto opere directamente sobre el disco local sin consumir un solo megabyte de VRAM en la GPU de la laptop.

---

## 7. Integración Nativa en Antigravity IDE: Servidor MCP `nvidia-nim`

Para replicar y superar las capacidades del servidor MCP `ollama-local`, se implementó el servidor nativo FastMCP `C:\Users\lenin\Documents\AIDevelopment\ollama\nvidia_mcp_server.py`, registrado en `C:\Users\lenin\.gemini\config\mcp_config.json`:

### 7.1. Herramientas Expuestas para Agentes en Antigravity
1. **`consultar_modelo_nvidia(prompt: str, modelo: str = "lightning")`:**
   - Permite delegar tareas de código y refactorización a `nvidia/nemotron-3.5-lightning-30b` (~2s de respuesta) o razonamiento de arquitectura masiva a `moonshotai/kimi-k3.1-pro` (1M tokens de ventana de contexto).
2. **`analizar_imagen_nvidia(image_path: str, question: str)`:**
   - Ingesta imágenes locales codificadas en Base64 directamente hacia el modelo multimodal `nvidia/nemotron-3.5-super-vl-120b-a12b`.
   - Ofrece una precisión visual sin alucinaciones (reconociendo geometrías, paletas de colores y marcas exactas) con 0% de consumo de memoria VRAM en la GPU local.

---

## 8. Política de Seguridad y Cero Secretos

Siguiendo el estándar de DevSecOps del proyecto:
* La clave real `NVIDIA_API_KEY=[REDACTED]` reside exclusivamente en `.env` (ignorado por `.gitignore`) y en la configuración local de Antigravity IDE.
* En el repositorio Git únicamente se rastrea `.env.example` con la plantilla pública `NVIDIA_API_KEY=[REDACTED]`.
* Toda rotación o adición de proveedores en la nube debe cumplir con la validación de GitGuardian antes de ser enviada al control de versiones.


================================================================================
# FILE: wiki/systems/dsh-local-scripts-and-automation.md
================================================================================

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


================================================================================
# FILE: wiki/systems/ai-usage-observability-pipeline.md
================================================================================

---
type: system
title: "Pipeline de Observabilidad IA (LiteLLM → Render → Supabase → Next.js)"
description: "Implementación P1: colector incremental scripts/ai_usage_collector.py, tabla llm_usage_hourly (RLS service_role), endpoints /api/ai/usage y /api/ai/summary en Cloud Relay y panel AiUsagePanel.tsx en Next.js."
tags: [observability, litellm, supabase, render, nextjs, telemetry, p1, zero-secrets]
created: 2026-12-19
updated: 2026-12-19
status: active
---

# Pipeline de Observabilidad IA (Fase P1)

Conecta los registros JSONL reales del proxy **LiteLLM** (`llm_calls.jsonl` en Windows/WSL) con **Render**, **Supabase Postgres** y el dashboard **Next.js** sin exponer prompts, respuestas ni credenciales.

> Relacionado:
> - Arquitectura objetivo en 3 planos: [unified-remote-ai-agent-stack.md](../concepts/unified-remote-ai-agent-stack.md)
> - Banco LiteLLM y `custom_callbacks.py`: [agent-orchestration-bench.md](agent-orchestration-bench.md)
> - Cloud Relay API: [cloud-relay-api.md](cloud-relay-api.md)

---

## 1. Componentes implementados

| Capa | Archivo | Función |
| :--- | :--- | :--- |
| **Migración Supabase** | `supabase/migrations/20261219173500_add_llm_usage_hourly.sql` | Tabla `public.llm_usage_hourly` (`PK (hour_bucket, alias)`), RLS habilitado, solo `service_role`. |
| **Cloud Relay store** | `cloud-relay/app/store.py` | `AiUsageStore` en memoria acotado (`MAX_BUCKETS = 400`) para operar incluso sin Supabase. |
| **Cliente Supabase** | `cloud-relay/app/supabase_client.py` | `sync_llm_usage()` (upsert idempotente) y `get_llm_usage_history(hours, alias)`. |
| **API Relay** | `cloud-relay/app/main.py` | `POST /api/ai/usage` (Bearer `METRICS_API_TOKEN`, `hmac.compare_digest`) y `GET /api/ai/summary` (JWT, `Cache-Control: private, max-age=30`). |
| **Colector stdlib** | `scripts/ai_usage_collector.py` | Lee `llm_calls.jsonl` (Python 3.8+ stdlib), agrupa por `(hour_bucket, alias)` con `P50`/`P95` y `count_429`, envía en lotes ≤ 100 (`timeout=10 s`). |
| **Dashboard Next.js** | `dashboard/src/lib/api.ts` + `dashboard/src/components/AiUsagePanel.tsx` | Tarjetas de peticiones, Prompt Cache Hit %, HTTP `429`, tokens de salida y tabla por alias. |

---

## 2. Validación en vivo (`--dry-run` sobre `llm_calls.jsonl`)

Ejecución real: `python3 scripts/ai_usage_collector.py --hours 720 --dry-run`

- **Log detectado:** `/mnt/c/Users/lenin/Documents/AIDevelopment/ollama/qwen3-8b-8k/logs/llm_calls.jsonl`
- **Cubetas horarias extraídas:** `70`
- **Hallazgo operativo real (2026-12-19 02:00–04:00 UTC):**
  - `nemotron-lightning-nvidia`: `98` OK (`0` errores, `~58%` cache hit, `P50 ~5.6–5.9 s`, `P95 ~13.6 s`).
  - `cohere-command-a-plus`: `30` OK (`0` errores, `~30.7%` cache hit, `P50 4.29 s`, `P95 8.60 s`).
  - **`kimi-k3-pro-nvidia`:** `8` fallos de `8` peticiones (`0` OK, `0` HTTP 429) con latencia **`~6,000,160 ms`** (~100 min), evidenciando timeouts excesivos en el cliente/proveedor cuando ese modelo queda colgado.

---

## 3. Uso operativo

```bash
# Vista previa local sin enviar datos
python3 scripts/ai_usage_collector.py --hours 48 --dry-run

# Envío hacia Cloud Relay (requiere CLOUD_RELAY_URL y METRICS_API_TOKEN)
CLOUD_RELAY_URL=https://xeon-nexus-cloud-relay.onrender.com \
METRICS_API_TOKEN="$METRICS_API_TOKEN" \
python3 scripts/ai_usage_collector.py --hours 48
```

### Estado desplegado en producción (2026-12-19)
- **Supabase (`rjnjdkkwsoxhgievxnjn`):** migración aplicada (`20261219174808_add_llm_usage_hourly`), Security Advisor `0 WARN / 0 ERROR` (5 avisos `INFO` esperados por RLS `service_role` only).
- **Render Cloud Relay:** desplegado vía commit `c8fb393` (`GET /api/ai/summary` responde `401` sin JWT).
- **GitHub Pages + CI:** `deploy.yml` (`50519223235`, `1m2s` `success`) y `ollama-agent-ci.yml` (`50519223209`, `12s` `success`).
- **Carga inicial verificada en `public.llm_usage_hourly`:** `70` cubetas, **`3,554` peticiones**, **`28` HTTP `429`** (`2026-12-09 23:00Z` → `2026-12-19 04:00Z`):

| Alias | Reqs | OK / Err | `429` | Prompt / Cached tokens |
| :--- | ---: | :---: | ---: | :--- |
| `nemotron-lightning-nvidia` | `3,396` | `3,362 / 34` | `28` | `127.68M` / `80.20M` (`62.8%`) |
| `cohere-command-a-plus` | `86` | `71 / 15` | `0` | `3.70M` / `1.40M` (`37.7%`) |
| `qwen3-agent-no-think` | `45` | `43 / 2` | `0` | `188.8k` / `0` |
| `unknown` | `16` | `0 / 16` | `0` | `0` / `0` |
| `kimi-k3-pro-nvidia` | `9` | `1 / 8` | `0` | `89` / `0` |
| `nemotron-super-vl-nvidia` | `1` | `1 / 0` | `0` | `19` / `0` |
| `groq-gpt-oss-120b` | `1` | `1 / 0` | `0` | `74` / `0` |

### Operación continua local (activo desde 2026-12-19)
- **Wrapper sin secretos:** `scripts/run_ai_sync.sh` (lee `METRICS_API_TOKEN` y origen de `METRICS_API_URL` desde `passive-income/.env` vía Python sin `eval`, `flock -n` anti-solapamiento, rotación `2 MiB`, `timeout 30s` por colector).
- **Crontab WSL (`cron.service` activo):** `*/5 * * * * /home/merolhack/fl/xeon-nexus-sentinel/scripts/run_ai_sync.sh`.
- **Log local:** `~/.local/state/xeon-nexus/ai_sync.log` (primera ejecución: `21` cubetas en ventana `48h` + `1` run `dsh`, `HTTP 200`).
- *Nota:* `.github/workflows/` no incluye auto-migración de Supabase; las migraciones `supabase/migrations/` se aplican vía Supabase MCP.


================================================================================
# FILE: wiki/systems/nextjs-dashboard.md
================================================================================

---
type: system
title: "Frontend Next.js en GitHub Pages"
description: "Panel de control estático con autenticación en cliente para monitoreo de telemetría y estado de servidores"
tags: [nextjs, react, tailwindcss, typescript, github-pages, ssg]
created: 2026-11-22
updated: 2026-12-19
---

# Frontend Next.js en GitHub Pages (`dashboard`)

## 1. Arquitectura de Exportación Estática

La aplicación está construida sobre **Next.js 14+** con App Router y configurada con `output: 'export'`. Esto permite que el sitio se compile a un conjunto de ficheros HTML, JS y CSS listos para ser servidos por la infraestructura CDN de GitHub Pages sin costo.

## 2. Componentes Clave

1. **`AuthGuard.tsx`**: Componente de orden superior que intercepta la navegación. Comprueba la validez del token JWT almacenado en `sessionStorage`; si expira o no existe, redirige de inmediato a `/login`.
2. **`ServerMetrics.tsx`**: Representación gráfica y métricas en tiempo real de porcentaje de CPU por hilo, memoria RAM ocupada, swap, temperatura y latencia de red.
3. **`AiStatus.tsx`**: Monitor del motor de inferencia local. Indica el modelo activo, velocidad de procesamiento en tokens por segundo (tok/s) y latencia al primer token (TTFT).
4. **`MiningStatus.tsx`**: Panel de telemetría de XMRig con hashrate instantáneo (H/s), hilos asignados, shares validados y estado del semáforo de gobernanza de recursos.
5. **`lib/crypto.ts`**: Utilidad criptográfica cliente que calcula el resumen SHA-256 o PBKDF2 de la contraseña antes de su transmisión a la API.

> **Actualización 2026-12-19:** `page.tsx` usa un único polling consolidado a `GET /api/snapshot` cada `20 s` (pausado cuando `document.hidden`), `ServerMetrics.tsx` muestra estado multi-nodo `ONLINE/OFFLINE` real y `TrafficPanel.tsx` renderiza PacketStream, EarnApp, MystNodes e histórico de 7 días desde Supabase. Ver [passive-income-bandwidth-sharing.md](passive-income-bandwidth-sharing.md) y [telemetry-evolution-and-external-consumers.md](../synthesis/telemetry-evolution-and-external-consumers.md).

## 3. Parámetros de Configuración (`next.config.mjs`)
- `basePath`: `'/xeon-nexus-sentinel'`
- `trailingSlash`: `true`
- `images`: `{ unoptimized: true }`


================================================================================
# FILE: wiki/systems/github-copilot-byok-nvidia-groq.md
================================================================================

---
type: system
title: "Uso de NVIDIA NIM y Groq en GitHub Copilot mediante BYOK"
description: "Compara los proveedores de Vixl/LiteLLM con el catálogo de Copilot y registra el camino BYOK y su estado de validación local."
tags: [github-copilot, vscode, byok, nvidia-nim, groq, litellm, vixl]
created: 2026-11-30
updated: 2026-11-30
---

# Uso de NVIDIA NIM y Groq en GitHub Copilot mediante BYOK

## Conclusión

Los alias de NVIDIA NIM y Groq usados por Vixl no se agregan automáticamente al catálogo de modelos hospedados por GitHub Copilot. Vixl tiene su propio registro de proveedores y se conecta a LiteLLM; Copilot no lee esos archivos ni las credenciales de Vixl.

VS Code sí ofrece una ruta distinta: configurar un endpoint personalizado BYOK (Bring Your Own Key) para el harness de Copilot. La opción permite que el chat use un endpoint compatible como LiteLLM, sujeto a que BYOK esté habilitado, a que la configuración del proveedor sea compatible y a las políticas de la organización. Esto no convierte el modelo externo en un modelo hospedado o facturado por GitHub.

## Diferencia entre Vixl y Copilot

La ruta que documenta el proyecto es:

```text
Vixl → LiteLLM en localhost:4000/v1 → Ollama, NVIDIA NIM o Groq
```

Vixl selecciona los alias configurados en `providers.json`. LiteLLM resuelve el alias, aplica el adaptador del proveedor y conserva las credenciales upstream en el entorno local. Los artículos [Stack Vixl/LiteLLM/Ollama](./local-autonomous-agent-stack-vixl-litellm.md) y [NVIDIA NIM con LiteLLM](./hybrid-cloud-inference-nvidia-nim.md) describen esos mapeos.

Copilot tiene dos caminos diferentes:

1. **Catálogo integrado de Copilot:** contiene los modelos que GitHub publica para Copilot. Los alias arbitrarios `kimi-k3-pro-nvidia`, `nemotron-super-vl-nvidia` y `groq-gpt-oss-120b` no pasan a ese catálogo por existir en LiteLLM.
2. **BYOK de VS Code:** un modelo personalizado se configura como endpoint en VS Code y se invoca desde el chat/harness compatible. Si se usa LiteLLM, Copilot debe poder alcanzar su URL y autenticarse con la clave maestra de LiteLLM. LiteLLM continúa manejando las claves NVIDIA/Groq upstream.

Las solicitudes BYOK van al proveedor configurado, no a la API de inferencia de GitHub. Por ello, el uso, la facturación y el tratamiento de datos dependen del endpoint y de sus proveedores. La compatibilidad con chat no garantiza compatibilidad agéntica: para aparecer o funcionar como modelo de agente, el modelo y el proxy deben soportar llamadas a herramientas y el formato de API que VS Code use.

## Estado comprobado en esta laptop

Comprobaciones de solo lectura realizadas el 2026-11-30, sin mostrar ni enviar claves:

| Comprobación | Resultado | Qué demuestra |
|---|---|---|
| VS Code | Versión 1.148.0 | La instalación local es reciente; la versión por sí sola no activa BYOK. |
| `chat.agentHost.byokModels.enabled` | Sin configurar en `settings.json` | BYOK no aparece habilitado explícitamente en la configuración inspeccionada. |
| `chatLanguageModels.json` | Solo contiene el proveedor Ollama con endpoint `localhost` | No hay un registro visible de LiteLLM, NVIDIA NIM ni Groq en esa lista. |
| `http://127.0.0.1:4000/health/liveliness` | Respuesta de salud disponible | El proceso LiteLLM responde localmente. |
| `http://127.0.0.1:4000/v1/models`, sin autorización | HTTP 401 | El catálogo requiere autenticación; no es una prueba de fallo del proxy ni una llamada a un modelo. |

No se completó una conversación BYOK desde el selector de Copilot. Computer Use no está disponible en esta sesión desatendida, la configuración actual no registra LiteLLM y no se proporcionó una clave maestra para autenticar la prueba. Por tanto, no se afirma que NVIDIA o Groq ya funcionen dentro de Copilot.

## Procedimiento recomendado para una prueba controlada

1. En VS Code, habilitar `chat.agentHost.byokModels.enabled` según la documentación oficial vigente y abrir la administración de modelos del chat.
2. Añadir un endpoint personalizado que use la API Chat Completions compatible con OpenAI de LiteLLM. Para un proceso de VS Code local en Windows, la URL esperada es `http://127.0.0.1:4000/v1`; si el host de VS Code está en WSL u otro entorno, usar una dirección alcanzable desde ese proceso.
3. Registrar el alias exacto de LiteLLM que se quiere probar, por ejemplo `groq-gpt-oss-120b` o `kimi-k3-pro-nvidia`. No copiar al archivo del proyecto claves NVIDIA/Groq ni la clave maestra de LiteLLM.
4. Introducir la clave maestra de LiteLLM únicamente en el flujo seguro que solicite VS Code. Una respuesta 401 indica que la autenticación del proxy no se resolvió; no se debe reemplazar la clave por una clave upstream sin confirmar el esquema de LiteLLM.
5. Hacer primero una consulta inocua de texto y confirmar una respuesta visible. Después, probar llamadas a herramientas por separado con un modelo que soporte tool calling. Registrar solo modelo, estado HTTP, duración y resultado; no guardar prompts, respuestas privadas ni cabeceras de autorización en logs.

La integración recomendada es Copilot BYOK → LiteLLM → alias autorizado, no una conexión directa del navegador o del dashboard a NVIDIA/Groq. Mantener el proxy limitado a localhost; no exponer el puerto 4000 a Internet.

## Referencias

- [Stack de Vixl, LiteLLM y Ollama](./local-autonomous-agent-stack-vixl-litellm.md)
- [Inferencia con NVIDIA NIM y LiteLLM](./hybrid-cloud-inference-nvidia-nim.md)
- [VS Code: Model providers](https://code.visualstudio.com/docs/agent-customization/model-providers)
- [VS Code: Language models](https://code.visualstudio.com/docs/agent-customization/language-models)
- [VS Code: Agent harnesses](https://code.visualstudio.com/docs/agents/run/agent-harnesses)
- [GitHub Copilot: Bring your own key](https://docs.github.com/en/copilot/concepts/models/bring-your-own-key)
- [GitHub Copilot: Supported models](https://docs.github.com/en/copilot/reference/ai-models/supported-models)


================================================================================
# FILE: wiki/systems/remote-admin-android-cloud-relay.md
================================================================================

---
type: system
title: "Administración Remota desde Android y Viabilidad del Cloud Relay"
description: "Evaluación del acceso móvil por Telcel 5G, administración de laptop y Xeon, escritorio remoto y posible plano de control en FastAPI"
tags: [remote-admin, android, telcel-5g, tailscale, teamviewer, rustdesk, cloud-relay, security]
created: 2026-11-30
updated: 2026-11-30
---

# Administración Remota desde Android y Viabilidad del Cloud Relay

## Contexto y conclusión

Durante el viaje, el único dispositivo del usuario será un celular Android conectado a Telcel 5G; la laptop Windows 11 y el HP ProLiant con AlmaLinux 9 headless permanecerán en casa. Es viable administrar ambos, pero el camino fiable es primero una VPN privada tipo mesh/overlay y herramientas adecuadas para cada nodo. El Cloud Relay actual no es un plano de control y no debe recibir comandos hasta ser ampliado y endurecido.

No se verificó la configuración real del APN, cobertura, CGNAT ni filtrado de UDP de Telcel. No se debe depender de una IP pública en el celular: el teléfono inicia conexiones salientes. Una VPN overlay puede atravesar NAT; si no logra una conexión directa, Tailscale documenta el uso de relés DERP, con menor rendimiento. Hay que probarlo con Wi-Fi apagado y solo datos móviles.

## Estado actual del stack

| Componente | Evidencia actual | Implicación para acceso desde Android |
|---|---|---|
| Dashboard Next.js | `output: 'export'`, publicado como archivos estáticos. Consulta telemetría y ahora incluye una consola de prompts que llama al agente local por HTTPS/Tailscale Serve. | Desde el celular requiere Tailscale activo, el agente configurado y un token por nodo. Envía texto para inferencia, no administra servicios ni ejecuta comandos. El enlace a Cockpit y el ejemplo SSH siguen apuntando a direcciones LAN fijas. |
| Cloud Relay FastAPI | Rutas de salud, login, ingestión de telemetría, última muestra e historial. | No hay API de nodos, cola de tareas, recepción de resultados ni autenticación de agentes. |
| Persistencia | `TelemetryStore` usa un `deque` en RAM para 100 muestras. La ruta latest devuelve una muestra de ejemplo si está vacío. | El historial se pierde al reiniciar o suspender el proceso; el ejemplo no prueba que el servidor doméstico esté conectado. El endpoint de salud prueba el proceso Relay, no la disponibilidad de los equipos. |
| Daemon AlmaLinux | Servicio `systemd` que recopila métricas localmente y las envía al Relay; consulta Ollama en localhost. | Es telemetría unidireccional, no es un receptor de órdenes. Está configurado como `root`; no debe reutilizarse como agente de comandos sin separar privilegios. Algunos campos de estado son estáticos o valores de demostración, no mediciones verificadas. |
| Laptop Windows | La Wiki documenta Vixl, LiteLLM y Ollama locales. No se encontró un agente receptor de tareas o telemetría de laptop. | El Relay no puede invocar el stack ni conocer su estado. Un agente nuevo tendría que ejecutarse al iniciar Windows y conectarse de salida. |
| Relay en Render Free | `render.yaml` declara el plan `free`. La documentación actual de Render señala suspensión tras 15 minutos sin tráfico entrante y reactivación que puede tardar aproximadamente un minuto. El primer chequeo real de `/api/health` agotó 5 s; el segundo respondió HTTP 200 con cero muestras en buffer. | No es una base fiable para comandos urgentes. El resultado con cero muestras no confirma si el daemon doméstico está enviando telemetría. Un buffer RAM tampoco es una cola persistente; el filesystem gratuito es efímero. |

El collector también incluye valores de respaldo para sensores/estado; por ejemplo, el estado de iLO se etiqueta de forma estática. La interfaz actual no debe presentarse como verificación operativa de iLO, de la GPU ni de que el modelo esté listo. Añadir a la telemetría un `last_seen` real por nodo y separar `unknown`, `stale` y `online`.

## Acceso recomendado con Android y Telcel 5G

### Xeon AlmaLinux headless

1. Instalar un cliente VPN overlay en Android y en AlmaLinux (y preferiblemente también en Windows), con identidad de usuario individual, MFA y ACL que permitan solo los destinos y puertos necesarios.
2. Desde Android, usar un cliente SSH para conectarse por la IP/hostname privado de la VPN con clave protegida por Android. Crear una cuenta administrativa no-root; limitar `sudo` y deshabilitar acceso remoto root por contraseña.
3. Abrir Cockpit en el navegador de Android solo sobre la VPN cuando se necesite una interfaz web. Para logs, reinicio de servicios y diagnóstico, SSH suele ser más manejable que controlar un escritorio remoto en una pantalla pequeña.
4. Mantener el host Linux sin entorno gráfico. El servidor no tiene un escritorio que proyectar; el acceso por terminal y servicios web es el ajuste natural para este nodo.

Si se necesita acceso a iLO con el servidor apagado, un cliente VPN instalado únicamente en AlmaLinux no basta. Se requiere un router/gateway VPN siempre encendido que pueda alcanzar la interfaz iLO, y primero hay que comprobar las funciones reales y licencia de esa generación de iLO.

### Laptop Windows

Para administración habitual, conectarse por VPN y usar una herramienta remota autenticada. Para la interfaz gráfica de Vixl, TeamViewer Host con acceso desatendido o RustDesk son opciones de contingencia si se instalan y prueban antes del viaje. La laptop debe estar enchufada, sin suspensión, conectada a Internet y con los servicios de modelo/agente iniciados.

Un IDE completo en pantalla de teléfono es incómodo incluso cuando la conexión funciona. El escritorio remoto debe reservarse para una emergencia visual; para la mayoría de operaciones, priorizar una vista móvil de estado, SSH o acciones pequeñas y explícitas.

## ¿Se puede ampliar `cloud-relay` para administrar los dispositivos?

**Sí, técnicamente**, pero se recomienda usarlo como corredor de trabajos limitado, no como shell remoto ni como proxy directo de Ollama:

1. Añadir identidad por dispositivo y endpoints de trabajos: crear, consultar estado, reclamar, renovar lease, confirmar resultado y cancelar. Las credenciales de agente deben ser distintas de JWT de usuario y del token de telemetría.
2. Usar persistencia duradera para los trabajos, resultados y auditoría. La cola debe tener `job_id`, nodo destino, tipo de tarea, vencimiento, idempotencia, intentos, estado y límites de tamaño. No usar `TelemetryStore` ni filesystem efímero. Render Free no es adecuado para una cola de control con entrega inmediata; evaluar un plan siempre activo y almacenamiento persistente, o elegir una conexión privada directa.
3. Ejecutar agentes separados, de privilegio mínimo, en Windows y AlmaLinux. Deben iniciar con el sistema y hacer polling/long-polling por HTTPS saliente. Así los agentes domésticos pueden conectarse aun detrás de NAT; no se abren puertos administrativos en el router.
4. Una tarea `prompt` debe enviar texto al modelo local y devolver una respuesta. No permitir que el prompt genere o ejecute comandos, herramientas MCP, scripts o acceso arbitrario a archivos. Las operaciones administrativas deben ser una lista cerrada con parámetros validados, aprobación humana para cambios, caducidad y auditoría.
5. Separar control y observabilidad: reportar heartbeat real, versión de agente, nodo y disponibilidad del modelo; el dashboard debe mostrar nodos y trabajos de forma legible desde Android. Redactar secretos y contenido sensible de los logs.

La complejidad operativa de una cola en la nube puede no ser necesaria para el viaje: VPN + SSH/Cockpit y acceso gráfico opcional a Windows cubren la administración. El Cloud Relay tiene sentido si se quiere enviar prompts desde el dashboard y recibir respuestas incluso cuando el usuario no está conectado a la VPN. Si se usa un Relay SaaS, el contenido de prompts y resultados transita por ese proveedor; no enviar secretos.

## TeamViewer, RustDesk y alternativas

| Opción | Uso apropiado | Limitaciones en este caso |
|---|---|---|
| VPN overlay + SSH/Cockpit | Opción principal para AlmaLinux y administración general desde Android. No requiere que el teléfono acepte conexiones entrantes ni abrir puertos domésticos; usa relé si no se logra P2P. | Requiere instalar/configurar clientes y ACL antes del viaje. La terminal requiere algo de comodidad técnica; Cockpit en móvil debe probarse con la pantalla real. |
| TeamViewer | Posible respaldo gráfico para la laptop Windows mediante acceso desatendido y cliente Android. | No resuelve el diseño de un agente de prompts ni la administración del Linux headless. El terminal remoto oficial consultado es para Windows y requiere licencias Premium, Corporate o Tensor. La interfaz Vixl seguirá siendo poco cómoda en el celular. |
| RustDesk | Alternativa de escritorio remoto para la laptop Windows; tiene cliente Android y puede usar servidores de ID/relay propios. | El autoalojamiento requiere servicios/puertos públicos o un VPS alcanzable. Su guía de Linux indica que el acceso a la pantalla de login requiere X11 y Wayland es experimental; no encaja naturalmente con AlmaLinux Minimal headless. |
| Dashboard móvil | Lectura de métricas y consola de inferencia local tras configurar el agente privado. | No es un canal de recuperación del host ni ejecuta comandos. La telemetría puede mostrar datos de ejemplo y el agente aún requiere despliegue y prueba desde Android. |

**Recomendación:** usar VPN overlay como canal base; SSH y Cockpit para el Xeon; TeamViewer o RustDesk solo si se necesita la pantalla de Windows. No instalar una interfaz gráfica en el Xeon solo para control remoto. El nombre Telcel 5G no garantiza cobertura estable ni latencia fija; validar cortes, roaming, bloqueo de UDP y consumo real.

## Bloqueos de seguridad antes de añadir comandos

El código revisado tiene una contraseña enviada como SHA-256 determinista desde el navegador (es una credencial reutilizable, no cifrado), valores de autenticación de respaldo dentro del Relay, un secreto JWT generado al vuelo si falta configuración y CORS con origen comodín. `render.yaml` además contiene un hash fijo de login en el repositorio. El estado de login en `sessionStorage` y el guard del frontend no sustituyen autorización del servidor. Antes de crear endpoints de control: retirar valores fijos/default, rotar credenciales reales, exigir secretos configurados, endurecer autenticación/MFA, rate limit, CORS explícito, permisos por nodo y auditoría. No exponer `/docs`, SSH, Cockpit, RDP, iLO u Ollama directamente a Internet.

Hay credenciales en texto claro en algunas fuentes de la Wiki. No sincronizar el bundle completo a NotebookLM hasta depurar esas fuentes y rotar los valores; la autenticación y las fuentes preexistentes del cuaderno deben revisarse aparte.

## Validación previa al viaje

1. Desde el Android real, apagar Wi-Fi, usar Telcel 5G y comprobar conexión VPN a ambos nodos; revisar si el trayecto es `direct` o `relay` y probar después una red externa distinta.
2. Probar SSH con cuenta no-root y clave; abrir Cockpit por VPN; confirmar que ningún puerto administrativo está publicado en la WAN.
3. Dejar la laptop con pantalla apagada durante varias horas: probar reconexión VPN, TeamViewer/RustDesk si se elige, autoarranque de Ollama/LiteLLM/Vixl y efecto de suspensión/actualizaciones de Windows.
4. Reiniciar el Xeon y router; validar boot local, daemon, VPN y Cockpit. Simular corte de energía únicamente con una prueba controlada del UPS, incluyendo ONT/módem, router, repetidor y gateway VPN.
5. Comprobar el acceso fuera de banda a iLO con AlmaLinux apagado; si falla, documentar esa limitación y un procedimiento de recuperación.
6. Probar el dashboard en el teléfono: login, tamaño de texto, navegación, URL de relay, datos stale y respuesta tras el cold start. No considerar el endpoint de salud como heartbeat de los hosts.
7. Solo después, probar un agente de prompt con tarea inocua, timeout, expiración, reconexión, cancelación, respuesta duplicada y auditoría. Mantener acciones de shell fuera del alcance.

## Comparación con Gemini Notebook

Consulta a Gemini Notebook del 2026-11-30, efectuada en modo de solo pregunta para no volver a subir el bundle: recomendó Tailscale como plano privado y SSH/Mosh/tmux/Cockpit para AlmaLinux; RustDesk solo como respaldo gráfico para Windows; mantener el dashboard para monitoreo y no usar el escritorio remoto en la pantalla pequeña como canal principal. También coincidió en que Render Free puede dormir y que el buffer RAM no conserva telemetría.

**Coincidencias:** VPN overlay primero, servidor headless administrado por CLI/web, RustDesk/TeamViewer como herramientas de pantalla y cola/estado separado del dashboard actual.

**Diferencias y validación:** NotebookLM no encontró cobertura específica de Telcel ni fuentes sobre TeamViewer; no es evidencia de compatibilidad garantizada. Sus sugerencias de Northflank, Koyeb, Neon/Supabase y Cloudflare Workers/D1 quedan como hipótesis por evaluar, no decisiones. La documentación oficial actual de Render sí confirma suspensión a los 15 minutos, reactivación cercana a un minuto, filesystem efímero y expiración a 30 días de la base PostgreSQL gratuita. El primer chequeo en vivo del Relay expiró a los 5 s; uno posterior respondió HTTP 200 con `buffered_samples: 0`. Ninguna de esas respuestas prueba que el daemon esté enviando muestras actualmente ni identifica por qué falta el buffer.

El modo `--ask-only --ask="..."` añadido al sincronizador permite consultar NotebookLM sin compilar ni subir Wiki; se usó para esta comparación. Se publicó únicamente este artículo como fuente `XEON-NEXUS-SENTINEL-remote-admin-android-cloud-relay.md`; al completar el análisis se sustituyó esa misma fuente por su versión final, sin modificar ni borrar las demás. `--verify-only` confirmó 157 fuentes totales, autenticación activa y dos fuentes Wiki coincidentes (la captura maestra anterior y este artículo). La sincronización completa sigue bloqueada hasta sanear y rotar las credenciales presentes en otras fuentes.

## Fuentes oficiales consultadas

- [Instalar Tailscale en Android](https://tailscale.com/docs/install/android)
- [Puertos y relés DERP de Tailscale](https://tailscale.com/docs/reference/faq/firewall-ports)
- [Acceso desatendido de TeamViewer](https://www.teamviewer.com/en/global/support/knowledge-base/teamviewer-remote/remote-control/provide-unattended-remote-support/)
- [Terminal remoto de TeamViewer](https://www.teamviewer.com/en/global/support/knowledge-base/teamviewer-remote/remote-control/access-the-command-prompt-via-remote-terminal-connection/)
- [Cliente Android de RustDesk](https://rustdesk.com/docs/en/client/android/)
- [Cliente Linux de RustDesk](https://rustdesk.com/docs/en/client/linux/)
- [Autoalojamiento de RustDesk](https://rustdesk.com/docs/en/self-host/)
- [Límites de servicios gratuitos de Render](https://render.com/docs/free)

Para el diseño específico de envío de prompts al modelo local desde la aplicación, véase [remote-prompt-dispatch.md](./remote-prompt-dispatch.md). Esa propuesta mantiene separado el plano de inferencia del acceso SSH y no convierte el Relay actual en un ejecutor de comandos.


================================================================================
# FILE: wiki/systems/gemini-notebook-authentication.md
================================================================================

---
type: system
title: "Autenticación y sincronización de Gemini Notebook en Windows y WSL"
description: "Documenta el contexto local de autenticación de NotebookLM MCP, el efecto de ejecutar desde Windows o WSL y el flujo seguro de sincronización."
tags: [gemini-notebook, notebooklm, authentication, mcp, windows, wsl, synchronization]
created: 2026-11-28
updated: 2026-11-30
---

# Autenticación y sincronización de Gemini Notebook en Windows y WSL

## Modelo de autenticación

El servidor `@arlinamid/notebooklm-mcp` utiliza una sesión de navegador local de Google. `get_health` permite comprobar si ese proceso está autenticado; el Notebook ID identifica el cuaderno destino por separado. Si `get_health` indica `authenticated: false`, `setup_auth` requiere iniciar sesión de forma interactiva en el contexto donde se ejecuta el servidor.

La sesión del navegador contiene credenciales de tipo cookie. No leer, copiar, imprimir, subir ni versionar `state.json` o el perfil del navegador. La configuración de un proyecto debe guardar solo el Notebook ID, nunca la sesión.

## Hallazgo en `dqro.mx`

La documentación de [dqro.mx](../../../dqro.mx/wiki/syntheses/notebooklm-session-persistence-and-auth-rca.md) y su integración de Gemini Notebook describen:

- El mismo paquete `@arlinamid/notebooklm-mcp` y una comprobación `get_health` que debe indicar `authenticated: true`.
- Autenticación interactiva mediante `setup_auth` y estado local bajo `%LOCALAPPDATA%\notebooklm-mcp\Data\browser_state\`.
- Ejecución del servidor MCP en Windows mediante `npx.cmd`.
- Un heartbeat local programado que usa el estado del navegador. Es una implementación específica de `dqro.mx`; no es requisito para sincronizar este repositorio ni se ha validado aquí de forma independiente.

## Diferencia Windows/WSL

El proceso de este repositorio se ejecuta según el runtime que lo inicia. En Windows, el script selecciona `npx.cmd` y el paquete puede leer el perfil de NotebookLM de Windows. En WSL, `process.platform` es `linux`, se ejecuta `npx` y el paquete usa el contexto de usuario Linux, que puede no compartir el estado de `%LOCALAPPDATA%`.

El intento previo de sincronización se ejecutó desde WSL y `get_health` informó no autenticado. Después se comprobó únicamente la existencia —sin leer el contenido— del archivo de estado de NotebookLM en Windows. La comprobación `--verify-only` ejecutada con Node de Windows pasó `get_health` y `list_sources`, confirmando que el contexto Windows sí está autenticado. La diferencia de contexto Windows/WSL explica el error de autenticación observado en WSL; no se copiaron cookies.

El envío completo posterior inició `add_source`, pero su respuesta excedió el timeout de 10 segundos; no se puede afirmar que la nueva fuente se haya reemplazado correctamente. Una verificación inmediata no encontró títulos Wiki coincidentes; una verificación posterior encontró 163 fuentes totales, entre ellas tres títulos relacionados con la Wiki (dos con el nombre maestro de Xeon y uno `master-wiki-bundle.md`). Esto sugiere que una carga pudo completarse después del timeout, pero no identifica qué versión quedó guardada. Como el script solo comienza a borrar fuentes antiguas después de confirmar el éxito de `add_source`, no llegó a su fase explícita de borrado. No volver a subir ni eliminar a ciegas; primero confirmar el contenido/fecha de la fuente con una operación de lectura acotada.

Para este workspace WSL, ejecutar el script con Node de Windows desde una unidad temporal que `pushd` mapea para CMD:

```powershell
$repo = '\\wsl.localhost\ubuntu-20.04\home\merolhack\fl\xeon-nexus-sentinel'
$cmd = "pushd `"$repo`" && node.exe scripts\sync-wiki-to-notebook.mjs"
& $env:ComSpec /d /c $cmd
```

El script verifica `get_health` antes de subir la fuente. Si el resultado sigue siendo `authenticated: false` al ejecutarlo en Windows, completar `setup_auth` en Windows con el navegador/usuario correcto y repetir. No copiar las cookies desde Windows a WSL para evitar el inicio interactivo.

## Tarea programada de refresco en Windows (`dqro.mx`)

El refresco al iniciar sesión no lo ejecuta `scripts/sync-wiki-to-notebook.mjs` de este repositorio. La tarea `\DQRO_NotebookLM_Heartbeat` invoca directamente `node.exe` con [`dqro.mx/scripts/notebooklm-heartbeat.mjs`](../../../dqro.mx/scripts/notebooklm-heartbeat.mjs). Tiene disparadores `AtLogOn` y cada seis horas, `StartWhenAvailable=true`, límite de ejecución de cinco minutos y no está restringida por batería. La acción no es un wrapper de PowerShell; la ventana visible no es necesaria para conservar el resultado.

La tarea registra persistentemente en `%LOCALAPPDATA%\notebooklm-mcp\Data\logs\heartbeat.log` en UTF-8. Para verla correctamente desde PowerShell:

```powershell
Get-Content "$env:LOCALAPPDATA\notebooklm-mcp\Data\logs\heartbeat.log" -Encoding UTF8 -Tail 30
Get-ScheduledTaskInfo -TaskPath '\' -TaskName 'DQRO_NotebookLM_Heartbeat'
```

En la ejecución observada el 2026-11-30, el Programador reportó inicio a las 07:44:21 local y `LastTaskResult=0x00000002`. El log muestra que Edge headless llegó a `accounts.google.com`; el script define esa redirección como reautenticación necesaria y termina explícitamente con código 2. Por tanto, cerrarse la ventana no causó ese resultado: el proceso terminó y dejó evidencia en disco. El archivo `state.json` no se encontró en la ruta esperada durante una inspección posterior; al no leer ni copiar su contenido, queda pendiente determinar por qué desapareció. Si sigue ausente, la próxima ejecución terminará con el error de estado no encontrado (código 1) hasta que `setup_auth` lo restablezca.

Los registros previos que terminaban en `/trynow` no demuestran por sí solos que Google considerara autenticada la sesión: el heartbeat solo rechaza la URL si el host es `accounts.google.com`; no valida un elemento de NotebookLM ni consulta `get_health`. La verificación autoritativa después de `setup_auth` es `get_health` desde Windows. El log de `server.log` también mostró una ráfaga de `EPIPE` de un proceso MCP; es evidencia de una tubería cerrada al escribir, pero no confirma por sí sola la causa ni que esté relacionada con la redirección de Google.

## Verificación y límites

- Un `--dry-run` solo compila localmente el bundle; no prueba autenticación, no sube fuentes ni consulta el Notebook.
- `--verify-only` comprueba la autenticación y lista únicamente los títulos de fuentes de este proyecto, sin subir ni eliminar fuentes.
- `/v1/models` de LiteLLM no tiene relación con la autenticación de NotebookLM.
- La sincronización debe subir solo documentación revisada y sin credenciales. Mantener el log reciente y usar `type: "text"` al llamar `add_source`.
- El éxito requiere que el proceso Windows confirme salud/autenticación, que `add_source` devuelva éxito y que `ask_question` complete. No afirmar que se sincronizó solo porque el bundle local se generó o porque `list_sources` muestre una versión anterior.

## Autenticación interactiva y modo debug

El sincronizador incluye `--setup-auth` para llamar al tool MCP `setup_auth`; no agrega ni elimina fuentes, aunque sí recompila la copia local del bundle. El servidor abre el flujo de login de Google. Completarlo en la ventana del navegador y después ejecutar `--verify-only` para confirmar `authenticated: true`. Para una sesión dañada, el servidor también ofrece `re_auth`, pero puede cerrar sesiones activas; no usarlo como primer intento.

Ejecutar desde Windows con el mismo usuario que inicia el MCP:

```powershell
$repo = '\\wsl.localhost\ubuntu-20.04\home\merolhack\fl\xeon-nexus-sentinel'
$cmd = "pushd `"$repo`" && node.exe scripts\sync-wiki-to-notebook.mjs --setup-auth --debug && popd"
& $env:ComSpec /d /c $cmd
```

Después del login, verificar sin mutar fuentes:

```powershell
$cmd = "pushd `"$repo`" && node.exe scripts\sync-wiki-to-notebook.mjs --verify-only --debug && popd"
& $env:ComSpec /d /c $cmd
Get-Content "$env:LOCALAPPDATA\notebooklm-mcp\Data\logs\sync-wiki-to-notebook-debug.log" -Encoding UTF8 -Tail 50
```

`--debug` escribe JSON Lines en `%LOCALAPPDATA%\notebooklm-mcp\Data\logs\sync-wiki-to-notebook-debug.log` en Windows y en `$XDG_STATE_HOME/notebooklm-mcp/logs/sync-wiki-to-notebook-debug.log` (o `~/.local/state/...`) en Linux. Registra versión/plataforma de Node, etapas, tiempos de solicitudes MCP, `stderr` sanitizado y estado de autenticación; no registra argumentos de herramientas, contenido de Wiki/preguntas, cookies ni parámetros de URL. El `stderr` se procesa por líneas para evitar filtrar valores que lleguen divididos entre bloques; las líneas mayores de 8 KiB se descartan completas. El modo `--verify-only` no sube ni borra fuentes. Las solicitudes MCP de lectura tienen timeout de 10 segundos; `setup_auth`, `ask_question` y las mutaciones `add_source`/`delete_source` tienen un límite de 120 segundos. Si vence cualquiera, no asumir que la acción tuvo éxito.

## Última comprobación: 2026-11-30

Ejecutar `node.exe scripts\sync-wiki-to-notebook.mjs --verify-only` desde Windows inició el flujo, pero `get_health` devolvió `authenticated: false`. El script se detuvo antes de `list_sources`; no subió ni eliminó fuentes. Después se invocó `setup_auth` desde el MCP, pero la llamada agotó el timeout de 10 segundos; no se pudo confirmar si abrió el navegador ni si la autenticación terminó. Por tanto, la sesión sigue sin verificarse y el estado actual de las fuentes es desconocido. Una comprobación exitosa anterior no garantiza que la sesión siga vigente. Si se esperaba autenticación, revisar que se usa el perfil/cuenta de Windows correcto y completar `setup_auth` de forma interactiva en Windows; después validar otra vez con `--verify-only` antes de sincronizar.

En una ejecución posterior con `--verify-only --debug`, la primera inicialización del MCP excedió 10 segundos; al repetirla, el MCP inició en aproximadamente 1.6 segundos y `get_health` respondió en unos 30 ms con `authenticated: false`. El sincronizador salió antes de consultar fuentes. El proceso MCP hijo se cerró con su árbol y la inspección posterior no encontró un hijo nuevo. Esto confirma que el MCP puede responder y que el bloqueo restante es de autenticación; no confirma que `setup_auth` haya abierto o completado el login. Usar `--setup-auth --debug`, completar el flujo del navegador, y repetir la verificación.

Tras el login interactivo del usuario, la verificación Windows del 2026-11-30 devolvió `authenticated: true`. `get_health` respondió en unos 30 ms y `list_sources` en 4.85 s; se encontraron 158 fuentes totales y tres capturas Wiki coincidentes (`master-wiki-bundle.md` y dos `XEON-NEXUS-SENTINEL-LLM-WIKI-MASTER.md`). `--verify-only` no alteró fuentes. Antes de sincronizar, el script aplica un timeout de 120 segundos a `add_source` y `delete_source` para reducir el riesgo de que una carga lenta parezca fallida y deje duplicados; la sincronización normal elimina las capturas antiguas solo después de confirmar el alta de la nueva.

La sincronización Windows posterior completó `add_source` y eliminó las tres capturas antiguas; la verificación final confirmó `authenticated: true`, 156 fuentes totales y una sola fuente Wiki coincidente: `XEON-NEXUS-SENTINEL-LLM-WIKI-MASTER.md`. La ejecución terminó con código 0; la copia sincronizada corresponde al bundle compilado con SHA-256 `fe93236e9add...`.

## Latencias medidas y decisión sobre el timeout de preguntas

El sincronizador separa los límites: las solicitudes MCP generales usan 10 segundos y `ask_question` tiene su propio máximo de 120 segundos (`MCP_QUESTION_TIMEOUT_MS`). En los eventos de debug del 2026-11-30 se observaron dos respuestas completadas en aproximadamente 72 y 63 segundos, una solicitud que alcanzó el timeout real de 120 segundos y un intento inicial que expiró con el límite general de 10 segundos. Ese intento inicial no representa el límite actual de `ask_question`. Otro intento detenido manualmente a los 30 segundos tampoco alcanzó su máximo de 120 segundos; no debe registrarse como timeout de Gemini.

**Decisión:** conservar el límite de `ask_question` en 120 segundos y no aumentar el timeout general. Los tiempos completados están por debajo de ese máximo y la llamada que agotó 120 segundos fue seguida por una nueva pregunta que respondió en unos 63 segundos. La evidencia justifica mantener un límite explícito y acotado, no ampliar indiscriminadamente todas las operaciones. Si se repiten expiraciones reales de 120 segundos, registrar cada intento con `--debug` y comparar prompts concisos antes de considerar un aumento solo para `ask_question`; no relanzar una mutación ni asumir que una solicitud agotada no terminó del lado remoto.

## Sincronización selectiva y verificación de fuentes — 2026-11-30

El sincronizador permite publicar una página concreta con `--add-wiki-file=<ruta>` y reemplazar una existente con `--replace-wiki-file=<ruta>`. Ejecutar desde Windows con el mismo usuario que mantiene la autenticación local. No subir el bundle completo cuando solo se necesita actualizar una página revisada.

Las mutaciones `add_source` y `delete_source` usan ahora un timeout de 10 segundos (`MCP_SOURCE_MUTATION_TIMEOUT_MS`), acorde con la política anti-bloqueo. `--verify-only` lista los títulos de todas las fuentes del proyecto con prefijo `XEON-NEXUS-SENTINEL-`, además de los títulos históricos `master-wiki-bundle`; esa lista confirma presencia del título, no el contenido ni la fecha de la fuente. Si una mutación expira, no repetirla a ciegas: verificar los títulos y revisar el cuaderno antes de decidir si hace falta otro intento.

En una ejecución de diagnóstico, el intento de añadir `remote-mcp-over-tailscale.md` expiró a los 10 segundos. Una consulta posterior encontró el título de esa fuente, pero no se verificó su contenido ni se pudo demostrar que el intento hubiera actualizado la fuente. Por tanto, ese resultado no es evidencia suficiente para afirmar que el artículo quedó sincronizado en esa ejecución.

En la misma sesión, la consulta local a `qwen3:8b-8k` en `localhost:11434` agotó el límite de 10 segundos, y no había una herramienta `ollama-local` MCP disponible. No se obtuvo recomendación del modelo ni se enviaron datos a un servicio de inferencia externo.

## Ingesta del bundle maestro — 2026-11-30

El bundle generado contiene 38 documentos y 308187 caracteres: `AGENTS.md`, `SPEC.md`, `wiki/index.md`, las páginas Markdown de `wiki/` y `raw/`, y las últimas 150 líneas de `wiki/log.md`. No incluye código fuente ni `.env`. Antes de cargarlo se redactaron credenciales históricas de las páginas incluidas; el escaneo local no encontró firmas conocidas de credenciales, asignaciones activas, correo ni identificadores/IP de Tailscale. Las direcciones IPv4 privadas de la topología LAN permanecen en la documentación para conservar el contexto de red; no se incluye la IP del teléfono.

La llamada de carga completa agotó el límite de 10 segundos. La consulta posterior encontró 161 fuentes en total y seis fuentes Xeon, con dos fuentes tituladas `XEON-NEXUS-SENTINEL-LLM-WIKI-MASTER.md`. El aumento del conteo confirma que se registró otra fuente, pero no se leyó su contenido remoto y la fuente anterior no se eliminó. No repetir la carga ni borrar una versión hasta poder distinguirlas con una lectura segura.

---

## Regla Operativa para Autenticación Interactiva (2026-12-03)

- **PROHIBIDO** que un agente de IA ejecute `node.exe scripts/sync-wiki-to-notebook.mjs --setup-auth` mediante `run_command` (terminal en segundo plano): al correr fuera de la sesión interactiva de escritorio, la ventana gráfica de Chromium no se muestra al usuario y el comando queda colgado indefinidamente.
- **OBLIGATORIO:** cuando `notebooklm-mcp` reporte `authenticated: false`, el agente DEBE invocar directamente la herramienta MCP **`notebooklm-mcp:setup_auth`** (vía `call_mcp_tool`), esperar a que el usuario complete el inicio de sesión en la ventana del navegador que se abre en su escritorio, y posteriormente ejecutar `node.exe scripts/sync-wiki-to-notebook.mjs --if-changed`.

La documentación del bundle no contiene los archivos de aprovisionamiento que aún requieren una revisión local de credenciales. No compartir esos archivos ni afirmar que el repositorio completo está libre de secretos basándose únicamente en el escaneo del bundle.

## Referencias

- [Stack de Vixl, LiteLLM y Ollama](./local-autonomous-agent-stack-vixl-litellm.md)
- [Diagnóstico de turnos agénticos sin respuesta en Vixl](../concepts/vixl-agent-no-response-troubleshooting.md)
- [NVIDIA NIM y Groq en GitHub Copilot mediante BYOK](./github-copilot-byok-nvidia-groq.md)


================================================================================
# FILE: wiki/systems/dsh-remote-control-plane.md
================================================================================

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


================================================================================
# FILE: wiki/systems/cloud-relay-api.md
================================================================================

---
type: system
title: "Cloud Relay API en Python (FastAPI)"
description: "Microservicio REST intermediario para ingesta y distribución de telemetría en nubes SaaS gratuitas"
tags: [fastapi, python, cloud-relay, koyeb, zeabur, render, jwt]
created: 2026-11-22
updated: 2026-11-22
---

# Cloud Relay API en Python (`cloud-relay`)

## 1. Propósito de la Capa de Intermediación

Debido a que el servidor HP ProLiant se encuentra tras una conexión de banda ancha residencial (NAT de doble capa o Carrier-Grade NAT sin IP pública fija) y el frontend se ejecuta como archivos estáticos en GitHub Pages, el **Cloud Relay** actúa como puente público seguro de baja latencia.

## 2. Endpoints Expuestos

| Método | Ruta | Autenticación | Función |
| :--- | :--- | :--- | :--- |
| `POST` | `/api/telemetry` | Encabezado `X-Server-Token` | Recibe payload JSON del daemon en AlmaLinux y lo almacena en RAM circular |
| `GET` | `/api/telemetry/latest` | `Bearer <JWT_TOKEN>` | Devuelve la instantánea más reciente de métricas al frontend |
| `GET` | `/api/telemetry/history` | `Bearer <JWT_TOKEN>` | Devuelve una serie temporal con las últimas 100 muestras |
| `POST` | `/api/metrics` | `Bearer <METRICS_API_TOKEN>` | Recibe tráfico/estado de contenedores y MystNodes (`myst`) del `telemetry-watcher` (1 muestra por dispositivo, máx. 20) y persiste rollups diarios en Supabase |
| `GET` | `/api/snapshot` | `Bearer <JWT_TOKEN>` | Snapshot consolidado multi-nodo (`telemetry_latest`, `telemetry_by_node`, `metrics_by_device`, `supabase_enabled`) con `online`/`age_seconds` y `Cache-Control: no-store` |
| `GET` | `/api/metrics` | `Bearer <JWT_TOKEN>` | Devuelve la última métrica por dispositivo; ver [passive-income-bandwidth-sharing.md](passive-income-bandwidth-sharing.md) |
| `GET` | `/api/metrics/history` | `Bearer <JWT_TOKEN>` | Histórico diario de tráfico desde Supabase (`container_traffic_daily`, parámetro `days`) |
| `GET` | `/api/myst/history` | `Bearer <JWT_TOKEN>` | Histórico diario de MystNodes desde Supabase (`myst_node_daily`, parámetro `days`) |
| `GET` | `/api/telemetry/hourly` | `Bearer <JWT_TOKEN>` | Histórico horario de servidor desde Supabase (`server_telemetry_hourly`, parámetro `hours`) |
| `POST` | `/api/auth/login` | Público (Body JSON) | Valida usuario y contraseña cifrada emitiendo un JWT firmado |
| `GET` | `/api/health` | Público | Comprobación de estado para keep-alive y monitorización de uptime |

## 3. Aislamiento y Memoria Volátil

- El servicio mantiene un buffer circular `deque(maxlen=100)` en memoria volátil de Python.
- No utiliza bases de datos externas como PostgreSQL o Redis, garantizando un consumo de RAM inferior a 70 MB y adaptándose al nivel gratuito de Koyeb, Zeabur o Render.


================================================================================
# FILE: wiki/systems/almalinux-daemon.md
================================================================================

---
type: system
title: "Daemon de Telemetría en AlmaLinux 9"
description: "Servicio en segundo plano para recolección de métricas de CPU, RAM, temperatura, IA y minería en AlmaLinux 9"
tags: [almalinux, daemon, python, telemetria, systemd]
created: 2026-11-22
updated: 2026-12-19
---

# Daemon de Telemetría en AlmaLinux 9 (`xeon-sentinel`)

## 1. Responsabilidad y Funcionamiento

El daemon de telemetría reside en el servidor HP ProLiant ML150 G6 operando sobre **AlmaLinux 9 Minimal**. Su propósito es inspeccionar el estado del hardware, los procesos de inferencia local (`llama.cpp` o Ollama) y el minero XMRig (RandomX), empaquetando periódicamente un objeto JSON que se despacha vía HTTP POST al Cloud Relay.

## 2. Métricas Recolectadas

1. **CPU y Frecuencia:** Lectura diferencial de `/proc/stat` y `/proc/cpuinfo` calculando el porcentaje de uso por núcleo e integral.
2. **Memoria y NUMA:** Lectura de `/proc/meminfo` (MemTotal, MemFree, Buffers, Cached) y desglose de páginas locales vs remotas vía `numastat`.
3. **Sensores Térmicos:** Extracción mediante `sysfs` (`/sys/class/thermal/` o `coretemp`) o comando IPMI BMC.
4. **Estado de IA Local:** Sonda HTTP hacia el endpoint `/api/tags` o `/api/ps` de Ollama / `llama.cpp` server para medir modelos cargados y tiempos de generación.
5. **Estado de Criptominería:** Consulta al endpoint HTTP local de XMRig (`http://127.0.0.1:18088/1/summary`) extrayendo hashrate a 10s, 60s, 15m y temperatura de encapsulado.

## 3. Configuración y Ejecución

- **Archivo de Configuración:** `server/daemon/config.yaml`
- **Servicio Systemd:** `server/systemd/xeon-sentinel.service`
- **Cadencia de Publicación:** Cada `30` segundos en condiciones normales (`interval_seconds: 30`, reducido desde `5 s` → -83% POST/día), con reintentos exponenciales ante fallos de red.
- **Trazabilidad de mejoras y consumo externo:** véase [telemetry-evolution-and-external-consumers.md](../synthesis/telemetry-evolution-and-external-consumers.md).


================================================================================
# FILE: wiki/systems/dual-wan-and-repeater-network-topology.md
================================================================================

---
type: system
title: "Topología de Red Autónoma: Repetidor AC1200, IP Aliasing y Estrategia Multi-ISP"
description: "Arquitectura de desacoplamiento de la laptop para operación 24/7 del servidor HP mediante repetidor WiFi, direccionamiento IP múltiple y aprovechamiento de Megacable (Fibra) y EniNetworks (WISP)"
tags: [networking, repeater-bridge, ip-aliasing, dual-wan, megacable, eninetworks, headless-24-7, depin-multi-ip]
created: 2026-11-26
updated: 2026-11-26
---

# Topología de Red Autónoma: Repetidor AC1200, IP Aliasing y Estrategia Multi-ISP

## 1. El Desafío: Desacoplamiento de la Estación de Trabajo
* **Situación Inicial:** El servidor HP ProLiant ML150 G6 se encontraba conectado directamente al puerto Ethernet de la laptop mediante Conexión Compartida a Internet (ICS) en Windows (`192.168.137.1` -> `192.168.137.50`).
* **Limitación Operativa:** La laptop es una estación móvil de trabajo que no puede permanecer conectada por cable de forma permanente. Apagarla, reiniciarla o trasladarla desconectaba al servidor de Internet e interrumpía los servicios desatendidos.
* **Objetivo de Infraestructura:** Otorgar al servidor HP ProLiant conectividad de red y salida a Internet **100% autónoma 24/7**, accesible desde cualquier punto de la casa por WiFi sin necesidad de cables hacia la laptop.

---

## 2. Topología Física con Repetidor WiFi Dual-Band AC1200

El repetidor AC1200 dispone de radio dual (2.4 GHz y 5 GHz hasta 867 Mbps) y **2 puertos LAN Ethernet RJ-45 (10/100 Mbps)**:

```text
[ Módem Megacable (Fibra Óptica) ]
         │
         │  (Enlace WiFi 5 GHz)
         ▼
[ Repetidor AC1200 en Modo Puente / Extender ] (Junto al servidor)
         ├── Puerto LAN 1 (RJ45) ──► HP ProLiant Puerto Inferior (enp4s0) -> AlmaLinux 9
         └── Puerto LAN 2 (RJ45) ──► HP ProLiant Puerto Superior (iLO 100i) -> Gestión Hardware
```

### Protocolo de Despliegue Físico:
1. **Ubicación:** Enchufe eléctrico inmediato al chasis HP ProLiant ML150 G6.
2. **Vinculación Inalámbrica:** El repetidor se asocia por WiFi en la banda de **5 GHz** al módem de **Megacable** para garantizar mínima latencia y máxima tasa de transferencia sin saturación del espectro de 2.4 GHz.
3. **Conexiones Cableadas Cortas:**
   * **Puerto LAN 1 del Repetidor:** Conectado al puerto inferior Gigabit (`enp4s0`, controlador Broadcom BCM5723) del servidor. Cursa el tráfico de producción de AlmaLinux 9 (SSH, DeNet Storage, DePIN y APIs).
   * **Puerto LAN 2 del Repetidor:** Conectado al puerto superior Fast Ethernet (`iLO 100i Mgmt`) del servidor. Permite gestión remota fuera de banda (encendido, apagado, ciclos de energía y consola BIOS remota) a través de la red local.
4. **Acceso Inalámbrico desde la Laptop:** La laptop se conecta normalmente a la red WiFi del hogar y accede al servidor por SSH (`ssh root@<IP_Megacable>`) con total movilidad.

---

## 3. Direccionamiento IP y Gestión Multi-IP en AlmaLinux 9

Para mantener la compatibilidad con el entorno de laboratorio actual y permitir reconectar el cable directo de la laptop cuando se requiera máxima velocidad (1 Gbps) para inferencia de IA distribuida, se implementa una estrategia de **IP Aliasing (Múltiples IPs en la misma tarjeta física)**:

### A. Estructura de Direcciones en `enp4s0`:
1. **IP Primaria (Dinámica o Estática en LAN de Megacable):**
   * Asignada por el servidor DHCP del módem/repetidor (ej. `192.168.1.150/24` o `192.168.0.150/24`).
   * Configurada con la puerta de enlace predeterminada (*Default Gateway*) hacia Internet.
   * Utilizada para navegación, actualizaciones, DeNet Storage, DePIN y SSH general desde la casa.
2. **IP Secundaria Fija (Laboratorio de IA y Scripts):**
   * Configurada estáticamente como alias: `192.168.137.50/24`.
   * **Sin Gateway**, para evitar conflictos de enrutamiento con la salida principal a Internet.
   * Permite que si en algún momento se conecta el cable de la laptop directamente al servidor, la comunicación funcione de inmediato sin modificar scripts ni configuraciones.

### B. Comando de Configuración en AlmaLinux 9 (`nmcli`):
```bash
# Agregar la IP secundaria fija manteniendo la primaria del módem
nmcli connection modify enp4s0 +ipv4.addresses 192.168.137.50/24
nmcli connection up enp4s0
```

---

## 4. Opciones de Expansión Hardware (Dual-NIC Físico)

En caso de requerir aislamiento físico estricto de redes o conexión cableada simultánea a dos módems:
* **Slot PCIe Libre:** Instalar una tarjeta PCIe x1 Gigabit Ethernet (controlador Intel 82574L o Realtek RTL8111, costo aprox. 150 a 250 pesos MXN).
* **Adaptador USB-Ethernet:** Adaptador USB a Gigabit Ethernet conectado en los puertos traseros.
* **Separación de Tráfico:**
  * **NIC 1 (`enp4s0` Integrada):** Conectada 24/7 al repetidor/módem para tráfico público y DePIN.
  * **NIC 2 (PCIe / USB Nueva):** Enlace privado punto a punto de 1 Gbps reservado para la laptop (`192.168.137.50`) para inferencia RPC con `llama.cpp`.

---

## 5. Estrategia Multi-ISP: Megacable (Fibra) vs. EniNetworks (Antena WISP)

La disponibilidad de dos conexiones a Internet independientes y activas 24/7 bajo tecnologías físicas distintas ofrece una ventaja competitiva excepcional para la arquitectura:

| Parámetro | Conexión A: Megacable | Conexión B: EniNetworks |
| :--- | :--- | :--- |
| **Medio de Acceso** | Fibra Óptica (FTTH) | Inalámbrico de Microondas (Antena en Techo / WISP) |
| **Perfil de Tráfico** | Ancho de banda elevado (100–500+ Mbps), latencia ultra-baja (<10 ms), estabilidad frente a tormentas | Ancho de banda moderado, latencia 20–60 ms sensible al clima |
| **Dirección IP Pública** | Pool residencial / dinámico de Megacable | Pool de direcciones IP públicas de EniNetworks |
| **Rol Óptimo en el Ecosistema** | **Tráfico Crítico y Almacenamiento:**<br>• Nodo **DeNet Storage** (traslado veloz de fragmentos de datos)<br>• Acceso administrativo SSH, Cockpit y API Cloud Relay<br>• Descarga de modelos y paquetes RPM | **Monetización DePIN y Redundancia:**<br>• Nodo **Grass Network** (aprovecha una segunda IP pública residencial)<br>• **Failover de Respaldo:** Salida de emergencia si la fibra física sufre corte exterior<br>• Bots de scraping y monitoreo blockchain distribuido |

### Caso de Uso de Doble Monetización Residencial (Grass Network):
Las redes de compartición de ancho de banda descentralizado (DePIN) recompensan nodos según su dirección IP pública única:
* Colocar la laptop en la red de Megacable y el servidor en la de EniNetworks (o viceversa mediante dos interfaces de red) permite operar **dos nodos residenciales genuinos simultáneos**, duplicando la acumulación de recompensas de forma legítima sin incurrir en penalizaciones por duplicidad de IP.

## 6. Acceso administrativo remoto durante viajes (propuesta pendiente)

Consulta a Gemini Notebook del 2026-11-30: la opción preferida para administrar la infraestructura desde una red externa es una VPN privada tipo mesh/overlay (por ejemplo, Tailscale sobre WireGuard), instalada en AlmaLinux y en los dispositivos que viajarán. No se recomienda publicar SSH, Cockpit, RDP ni iLO mediante reenvío de puertos. Esta es una recomendación, no una configuración ya implementada.

### Diseño propuesto y límites

* **Servidor AlmaLinux:** mantenerlo conectado al repetidor y usarlo como nodo VPN de acceso a SSH y Cockpit. Restringir esos servicios al túnel o a la LAN de administración, usar una cuenta administrativa no-root, llaves SSH, MFA y reglas de acceso mínimas.
* **iLO 100i:** identificar primero su dirección de gestión y confirmar conectividad desde la LAN. Solo anunciar o enrutar el destino de iLO mediante la VPN; evitar anunciar toda la red doméstica si no es necesario. Si el gateway VPN está instalado en AlmaLinux, iLO no será alcanzable remotamente cuando AlmaLinux esté apagado o bloqueado. Para conservar acceso fuera de banda en ese caso se requiere otro gateway VPN siempre encendido en la misma red, por ejemplo un router compatible o un nodo auxiliar.
* **Laptop Windows 11:** si viaja con el usuario, puede ser cliente de la VPN para llegar al servidor. Si permanece en casa, Windows debe permanecer encendido, conectado y sin suspensión para aceptar administración remota; no depender de Wake-on-LAN hasta verificar soporte y funcionamiento a través de su enlace de red.
* **Túnel administrado:** puede ser una alternativa de contingencia para un servicio concreto, pero no sustituye automáticamente la conectividad IP privada necesaria para iLO. No exponer paneles administrativos directamente en Internet.

### Validaciones obligatorias antes del viaje

1. Reemplazar la batería CMOS agotada y probar varios arranques en frío y reinicios con la laptop apagada; verificar que AlmaLinux arranque desde el disco local sin depender de PXE ejecutado en la laptop.
2. Confirmar la IP, interfaz, firmware y capacidades/licencia reales de iLO 100i. No asumir que habrá consola remota gráfica o medios virtuales.
3. Comprobar si Megacable o EniNetworks usan CGNAT o entregan IP pública y probar el failover real. La fuente consultada afirma CGNAT, mientras esta Wiki documenta un pool público para EniNetworks; la condición actual queda sin verificar. Una VPN de conexiones salientes puede funcionar aun detrás de CGNAT.
4. Probar desde datos móviles: SSH, Cockpit sobre la VPN, RDP si la laptop queda en casa, ruta a iLO, reconexión después de reiniciar AlmaLinux y recuperación tras un cambio de WAN.
5. Confirmar MFA, ACL de VPN, firewall de mínimo privilegio, copias de seguridad y un método de recuperación que no dependa únicamente de la laptop.

La respuesta del Notebook no se aplicó literalmente: las afirmaciones sobre CGNAT, licencia de iLO, suspensión y rutas requieren verificación local. No se incorporan aquí credenciales ni valores de autenticación.

### Dashboard actual y ampliación futura (análisis 2026-11-30)

El dashboard Next.js usa `output: 'export'` y se publica como archivos estáticos en GitHub Pages. Actualmente consulta el último snapshot de telemetría, muestra estado del Xeon y presenta enlaces/indicadores de administración; no ejecuta acciones. El Cloud Relay solo implementa autenticación, salud, ingestión de telemetría y lectura de muestras. El daemon AlmaLinux envía telemetría saliente cada cinco segundos; no hay cola de comandos, agente de laptop ni canal de respuesta de instrucciones.

Para administrar y enviar prompts a modelos locales, la evolución segura sería:

1. Mantener el dashboard estático como interfaz, pero añadir al Cloud Relay una API de trabajos autenticada y una cola persistente con destino (`laptop` o `xeon`), vencimiento, estado, respuesta y auditoría. La cola actual de telemetría es volátil; no es una base apropiada para tareas remotas.
2. Ejecutar un agente limitado en cada equipo (servicio `systemd` en AlmaLinux y tarea/servicio de Windows en la laptop). Cada agente debe iniciar automáticamente y solicitar trabajos por una conexión saliente HTTPS autenticada; no abrir puertos entrantes en los módems. El agente llama únicamente al Ollama/LiteLLM local del equipo correspondiente y devuelve resultado/estado al Relay.
3. Separar usuario y dispositivos con credenciales distintas, permisos por nodo, MFA, expiración y rotación. Restringir CORS a los orígenes reales, usar almacenamiento duradero para trabajos y añadir límites de tamaño, frecuencia, reintentos y caducidad.
4. Tratar un prompt como texto para inferencia, no como permiso para ejecutar shell o herramientas MCP. Para acciones operativas, usar una lista cerrada de operaciones, validación de parámetros, confirmación humana, registros de auditoría y un interruptor de revocación. No enviar secretos al modelo ni al Relay.
5. Mostrar explícitamente “online/desactualizado” por equipo y estado de cada trabajo. El endpoint de telemetría actual puede devolver datos de ejemplo cuando aún no hay muestras; esos valores no deben habilitar ni aparentar control remoto.

El acceso inmediato durante el viaje debería ser una VPN privada entre los dispositivos del usuario, la laptop y el servidor; usar SSH/Cockpit/RDP solo dentro de esa red. El acceso al dashboard no sustituye la VPN. La laptop debe permanecer encendida y sin suspensión si se quiere enviarle prompts desde fuera; su agente puede usar el stack local solo si Windows/WSL y los servicios de modelo siguen ejecutándose. Para instrucciones sensibles, evitar que el contenido transite o quede almacenado en un Relay SaaS y preferir una ruta privada directa.

### Condiciones de disponibilidad con UPS

El UPS debe alimentar también ONT/módem, router, repetidor y cualquier gateway VPN, no solo el Xeon. Conectar su interfaz de señalización al host y configurar apagado ordenado cuando la batería llegue a un umbral seguro; probar el tiempo real de autonomía. Verificar además el arranque automático del servidor al restablecerse la energía y reemplazar la batería CMOS agotada antes del viaje: un UPS no evita una caída larga ni corrige la pérdida de configuración de BIOS.

### Observaciones de seguridad del código existente

El flujo de login del frontend envía un SHA-256 determinista, que funciona como credencial reutilizable; el guard del navegador solo valida expiración y no es una frontera de autorización. El Relay verifica JWT en sus rutas protegidas, pero existen valores de autenticación por defecto en código, y el middleware CORS permite cualquier origen. Antes de añadir control remoto se deben eliminar esos valores por defecto, rotar credenciales reales, fijar secretos mediante configuración segura, endurecer autenticación y restringir orígenes. No copiar los valores actuales a esta Wiki ni a NotebookLM.


================================================================================
# FILE: wiki/systems/ollama-agent-litellm-cbm-bridge.md
================================================================================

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


================================================================================
# FILE: wiki/systems/agent-orchestration-bench.md
================================================================================

---
type: system
title: "Banco de Pruebas agent-orchestration-bench (LiteLLM + Codebase Memory)"
description: "Análisis modular del proyecto paralelo /home/merolhack/fl/agent-orchestration-bench: proxy LiteLLM nativo en Windows, catálogo de 6 alias, límites gratuitos, Codebase Memory MCP, puente :4001 y resultados empíricos n=10."
tags: [agent-orchestration-bench, litellm, codebase-memory, ollama, nvidia-nim, groq, cohere, benchmark, dsh, opencode]
created: 2026-12-19
updated: 2026-12-19
status: active
---

# `agent-orchestration-bench` (LiteLLM + Codebase Memory + Benchmarks)

Proyecto paralelo en `/home/merolhack/fl/agent-orchestration-bench` diseñado para comparar orquestadores de agentes (`dsh`, `opencode`, `antigravity`) en tasa de éxito, consumo de cuota, caché de prompts, latencia y recursos locales bajo aislamiento `BENCH_RUN_AS=bench`.

> Documentación relacionada:
> - Scripts y automatizaciones en `~/.dsh/`: [dsh-local-scripts-and-automation.md](dsh-local-scripts-and-automation.md)
> - DeepSeek Harness (`0.3.0-rc.4`): [deepseek-harness-dsh.md](deepseek-harness-dsh.md)
> - Arquitectura unificada objetivo (Next.js + 8 componentes): [unified-remote-ai-agent-stack.md](../concepts/unified-remote-ai-agent-stack.md)
> - Observabilidad OpenTelemetry / Jaeger: [litellm-opentelemetry-jaeger-observability.md](litellm-opentelemetry-jaeger-observability.md)

---

## 1. Arquitectura de LiteLLM Proxy (Windows nativo vs Docker)

| Modalidad | Ubicación / Comando | Estado | Notas clave |
| :--- | :--- | :--- | :--- |
| **Windows nativo (principal)** | `C:\Users\lenin\Documents\AIDevelopment\ollama\qwen3-8b-8k\` (`127.0.0.1:4000`) | Activo | Plantillas en `scripts/windows/start-litellm.ps1` (interactivo) y `run-litellm-daemon.ps1` (Task Scheduler `LiteLLM-Proxy`). No consume los `15 GiB` de RAM de WSL2. |
| **Docker Compose (opcional)** | `docker compose --profile docker-proxy up -d` | Alternativa | Contenedor `bench-litellm` (`ghcr.io/berriai/litellm:main-stable`). **No levantar simultáneamente** con el nativo (conflicto en puerto `4000`). |
| **Puente auth SDK (`:4001`)** | `scripts/litellm_auth_bridge.py` (`ThreadingHTTPServer`, stdlib) | POC validado | Inyecta `Authorization: Bearer <LITELLM_MASTER_KEY>` porque `LocalOpenAIAgentConfig` de `google-antigravity 0.1.24` ignora `api_key` y `http_headers`. |

### Telemetría y callbacks (`custom_callbacks.py`)
- Registra cada llamada en `logs/llm_calls.jsonl` (ruta configurable vía `BENCH_LOG_PATH` / `BENCH_CALLS_LOG`).
- Campos capturados: `ts`, `alias`, `model`, `status`, `error`, `http_status`, `prompt_tokens`, `completion_tokens`, `cached_tokens`, `latency_s`.
- Coexiste con OpenTelemetry (`callbacks: ["otel", "custom_callbacks.proxy_handler_instance"]`) enviando trazas a `http://127.0.0.1:4318/v1/traces` (`OTEL_SERVICE_NAME=litellm-proxy`).
- `num_retries: 0` en `litellm_settings` para exponer los HTTP `429` reales en los logs en vez de ocultarlos.
- **Regla de red:** usar siempre `127.0.0.1`, nunca `localhost` (evita fallos IPv6 `::1` desde Node/Python en Windows y WSL2).

---

## 2. Catálogo de 6 alias LiteLLM y límites (`limits.yaml` + `RESEARCH.md`)

| Alias en proxy | Proveedor / Modelo real | Límite clave | Observaciones técnicas |
| :--- | :--- | :--- | :--- |
| `qwen3-agent-no-think` | `ollama_chat/qwen3:8b-agent` (`11434`) | Local (`8,188 MiB` VRAM) | **Regla crítica:** fijar `PARAMETER num_ctx 8192` en `Modelfile` (`6.2 GB`, `100% GPU`) y `think: false`. Con `16384` ocurre offload híbrido (`7.8 GB`, `20%/80% CPU/GPU`) y `cudaMalloc OOM`; LiteLLM con `drop_params: true` ignora `extra_body.options.num_ctx`. |
| `kimi-k3-pro-nvidia` | `openai/moonshotai/kimi-k3.1-pro` (NIM) | ~40 RPM compartido | Contexto largo vía `https://integrate.api.nvidia.com/v1`. |
| `nemotron-super-vl-nvidia` | `openai/nvidia/nemotron-3.5-super-vl-120b-a12b` (NIM) | ~40 RPM compartido | Multimodal / visión. |
| `nemotron-lightning-nvidia` | `openai/nvidia/nemotron-3.5-lightning-30b-a3b` (NIM) | ~40 RPM compartido | Alias por defecto de benchmark (`BENCH_MODEL`). |
| `groq-gpt-oss-120b` | `groq/openai/gpt-oss-120b` | 30 RPM, `1,000` RPD*, `200K` TPD, **`8K` TPM** | **Adaptador nativo `groq/` obligatorio** (evita HTTP `400` por `reasoning_content`). `8K TPM` es cuello de botella real en prompts agénticos. *Posible baja a `100` RPD sin confirmar. |
| `cohere-command-a-plus` | `openai/command-a-plus-05-2026` (Cohere) | Free tier (`limits.yaml`) | `436,000` tokens de contexto vía `https://api.cohere.ai/compatibility/v1`. |
| `openrouter-free` *(opcional)* | `openrouter/openai/gpt-oss-120b:free` | 20 RPM, `50` RPD | Comentado en `litellm_config.yaml`; los intentos fallidos cuentan contra cuota. |

> **Entorno medido:** Windows 11 (`i9-13900HX`, `31.7 GB` RAM, `RTX 4060 Laptop` `8,188 MiB` VRAM), WSL2 (`Ubuntu 20.04`, `15 GiB` RAM, `networkingMode=mirrored`, Python `3.8.10`, Docker `29.9.3`, `codebase-memory-mcp 0.9.0`). Todos los scripts del repo mantienen compatibilidad con Python 3.8+.

---

## 3. Integración con Codebase Memory MCP (`0.9.0`)

- **Proyecto original:** `DeusData/codebase-memory-mcp` (binario local con tree-sitter, 0 consumo de tokens para indexar).
- **Ruta binaria en WSL:** `/home/merolhack/.local/bin/codebase-memory-mcp`.
- **Nombre de grafo en bench:** `home-merolhack-fl-agent-orchestration-bench`.
- **Modo `stdio` (MCP):** `wsl.exe -d Ubuntu-20.04 -- /home/merolhack/.local/bin/codebase-memory-mcp`.
- **Modo UI HTTP opcional:** `--ui=true --port=9749` (puerto limpiado por `start-dsh-clean.sh` cuando queda ocupado).
- **Pre-indexado CLI sin gastar cuota:**
  ```bash
  /home/merolhack/.local/bin/codebase-memory-mcp cli index_repository '{"repo_path":"/ruta/al/repo"}'
  ```
- **Hallazgo A/B en benchmark:** solo OpenCode permite alternar `cbm on/off` vía `OPENCODE_CONFIG`. `dsh` y `antigravity` corren como `unmanaged` porque su config MCP es global. Además, dejar repos con cambios sin commitear puede hacer que el watcher de Codebase Memory reindexe en bucle.

---

## 4. Resumen de resultados empíricos (`results/REPORT*.md`)

### 4.1 `component-test` (`n = 10` por herramienta, `0` escapes, usuario `bench`)

| Reporte / Grupo | Modelo | `passed` | `clean_exit` | Mediana tiempo (s) | Mediana reqs LLM | Mediana input nuevo | `%` caché |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `dsh` (`REPORT-3way`, `unmanaged`) | `nemotron-lightning-nvidia` | **10/10** | **10/10** | **52.05** | **16.5** | **38,652** | — |
| `opencode` (`REPORT-3way`, `cbm: off`) | `nemotron-lightning-nvidia` | **10/10** | 8/10 (2 `EPIPE`) | 100.0 | 26.0 | 127,775 | — |
| `antigravity` (`REPORT-3way`, lote aparte) | `gemini-4-neon-high` | **10/10** | **10/10** | 152.9 | N/A (directo) | N/A (cuota 5h) | — |
| `dsh` (`REPORT.md`, intercalado) | `nemotron-lightning-nvidia` | 9/10 | **10/10** | **55.60** | **17.5** | **35,892** | **91.4%** |
| `opencode` (`REPORT.md`, intercalado) | `nemotron-lightning-nvidia` | 9/10 | 8/10 (2 `EPIPE`) | 111.0 | 26.0 | 118,359 | 83.1% |

*En `REPORT.md`, `dsh` consumió significativamente menos input nuevo por corrida (`p Holm = 0.0090`, Cliff δ = `+0.80`) y menor input nuevo por petición (`2,251` vs `4,307`).*

### 4.2 Tareas con alta contención de cuota (`429` reales en NIM)

| Tarea (`n = 10`) | Herramienta | `passed` | `clean_exit` | Errores `429` | Mediana tiempo (s) |
| :--- | :--- | :---: | :---: | :---: | :---: |
| `api-health` | `opencode` | 3/10 | 7/10 | 189 | 301.0 |
| `api-health` | `dsh` | 0/10 | 4/10 | 104 | 67.5 (`p Holm = 0.0005`, δ `+0.94`) |
| `refactor-codebase-memory` | `opencode` | 5/10 | 4/10 | 345 | 529.0 |
| `refactor-codebase-memory` | `dsh` | 2/10 | 3/10 | 124 | 142.0 |

**Lección arquitectónica:** con `num_retries: 0` en LiteLLM, las pruebas revelan que el cuello de botella real para ejecución multi-agente sobre NIM son los **HTTP `429`** (~40 RPM compartidos). Un stack remoto robusto necesita cola/serialización de tareas, lectura de `limits.yaml` y fallback controlado (1 salto) entre proveedores.

---

## 5. Runbooks y scripts clave reutilizables

- `scripts/windows/start-litellm.ps1` y `run-litellm-daemon.ps1` (gestión de LiteLLM en Windows).
- `custom_callbacks.py` (logger JSONL reusable en `xeon-nexus-sentinel` o un colector hacia Render/Supabase).
- `scripts/analyze.py` (estadística reproducible Mann-Whitney + Holm + bootstrap, solo stdlib Python 3.8+).
- `scripts/preflight.sh`, `scripts/bench_user_setup.sh`, `scripts/isolation_check.sh`.
- Runbooks en `agent-orchestration-bench/wiki/runbooks/`: `full-stack-startup-guide.md`, `dsh-anti-loop-and-boundaries.md`, `dsh-all-models-litellm.md`, `cohere-litellm-provider.md`, `antigravity-sdk-litellm-bridge.md`.


================================================================================
# FILE: wiki/systems/deepseek-harness-dsh.md
================================================================================

---
type: system
title: "DeepSeek Harness (dsh) 0.3.0-rc.4 en WSL2"
description: "Análisis modular de instalación, aislamiento de perfiles Cordis, integración LiteLLM y operación de DeepSeek Harness (@deepseek-ai/dsh@0.3.0-rc.4) en WSL2."
tags: [deepseek-harness, dsh, wsl2, node-24, cordis, litellm, profiles, ai-agents]
created: 2026-12-19
updated: 2026-12-19
status: active
---

# DeepSeek Harness (`dsh`) `0.3.0-rc.4` en WSL2

Análisis técnico y operativo del despliegue de **DeepSeek Harness** (`@deepseek-ai/dsh@0.3.0-rc.4`) como entorno web de orquestación agéntica en WSL2 (Ubuntu), aislado mediante el perfil de pruebas `web-0.3-test`.

> Documentación relacionada:
> - Plugin orquestador: [dsh-orchestrator-plugin.md](dsh-orchestrator-plugin.md)
> - Acceso remoto, pairing y seguridad: [dsh-remote-connection-and-security.md](../concepts/dsh-remote-connection-and-security.md)
> - Enrutamiento LiteLLM multi-provider: [dsh-litellm-multi-provider.md](../runbooks/dsh-litellm-multi-provider.md)
> - Consumo de telemetría externa desde `dsh`: [telemetry-evolution-and-external-consumers.md](../synthesis/telemetry-evolution-and-external-consumers.md)

---

## 1. Entorno de ejecución e instalación

| Componente | Valor verificado |
| :--- | :--- |
| Runtime | Node.js `v24.24.0` (`nvm use 24`, `nvm alias default 24`) |
| Gestor de paquetes | `npm v11.21.3` |
| Paquete global | `@deepseek-ai/dsh@0.3.0-rc.4` (`665` paquetes agregados en `46 s`) |
| Binario en WSL | `/home/merolhack/.nvm/versions/node/v24.24.0/bin/dsh` |
| Comando de inicio | `dsh --profile web-0.3-test` |
| Directorio de estado | `~/.dsh/` (`profiles/`, `sessions/`, `attachments/`, `storages/`) |

### Advertencias relevantes durante `npm install -g`

1. **Bloqueo de scripts post-instalación (`allowScripts` en npm 11):**
   Al instalar `0.3.0-rc.4`, npm 11 no ejecutó automáticamente los scripts de 4 dependencias:
   - `@deepseek-ai/dsh-subprocess-local@0.3.0-rc.4` (`postinstall: node scripts/ensure-spawn-helper.mjs`)
   - `koffi@3.1.1` (`install: node ./cnoke.cjs -P . -D src/koffi --prebuild --release`)
   - `node-pty@1.2.0-beta.15` (`install: node scripts/prebuild.js || node-gyp rebuild; postinstall: node scripts/post-install.js`)
   - `protobufjs@7.6.6` (`postinstall: node scripts/postinstall`)

   **Impacto operativo:** si fallan terminales interactivas (PTY) o el arranque de subprocesos locales en WSL, ejecutar la reinstalación autorizando explícitamente esos paquetes:

   ```bash
   npm install -g @deepseek-ai/dsh@0.3.0-rc.4 \
     --allow-scripts=@deepseek-ai/dsh-subprocess-local,koffi,node-pty,protobufjs
   ```

2. **Deprecación menor:** `node-domexception@1.0.0` (inofensiva; sugiere usar `DOMException` nativo de Node.js).

3. **Shells no interactivas:** en llamadas directas desde Windows PowerShell hacia WSL (`wsl.exe -- which dsh`), el shim de `nvm` no se carga en `PATH`; para automatización usar la ruta absoluta de Node 24 o invocar dentro de shell de login.

---

## 2. Estrategia de aislamiento de perfiles y respaldos

Antes de actualizar a la versión release candidate (`0.3.0-rc.4`), se clonó el perfil productivo y se respaldaron las sesiones:

```bash
cp -r ~/.dsh/profiles/web ~/.dsh/profiles/web-0.3-test
cp -r ~/.dsh/sessions ~/.dsh/sessions.bak
```

### Comparativa entre perfiles (`~/.dsh/profiles/`)

| Atributo | `web` (base previa) | `web-0.3-test` (`0.3.0-rc.4`) |
| :--- | :--- | :--- |
| Bundles en `package.json` | `@deepseek-ai/dsh-base`, `@deepseek-ai/dsh-web-app`, `@lovedolove/dsh-codebase-memory-mcp` | `@deepseek-ai/dsh-base`, `@deepseek-ai/dsh-web-app`, `@aiwayds/dsh-orchestrator` (`1.8.1`) |
| Dependencias extra | `dsh-at-file`, `dsh-browser`, `dsh-hud`, `@lovedolove/dsh-codebase-memory-mcp` | Solo `@aiwayds/dsh-orchestrator` |
| Modelo por defecto | `litellm` → `nemotron-lightning-nvidia` (según runbook 2026-12-15) | `dsh-orchestrator` → `orchestrator` (planner/executor) |
| Catálogo LiteLLM | 5 modelos (`qwen3`, 3 NIM, `groq-gpt-oss-120b`) | 6 modelos (agrega `cohere-command-a-plus`) |

**Deriva detectada:** `web-0.3-test` no hereda actualmente `@lovedolove/dsh-codebase-memory-mcp`, `dsh-at-file`, `dsh-browser` ni `dsh-hud`. Si se promueve `web-0.3-test` a perfil principal, conviene evaluar la reincorporación de `dsh-codebase-memory-mcp` para mantener alineación con el grafo semántico del repositorio.

---

## 3. Arquitectura de composición Cordis

En `dsh`, `~/.dsh/profiles/web-0.3-test/cordis.yml` permanece vacío (`[]`) de forma intencional. El árbol efectivo de configuración se compone en capas ordenadas:

```text
[package.json -> dsh.profile.bundles]
   1. @deepseek-ai/dsh-base
   2. @deepseek-ai/dsh-web-app
   3. @aiwayds/dsh-orchestrator
            │
            ▼
[~/.dsh/profiles/web-0.3-test/cordis.patch.yml]   (override del perfil)
            │
            ▼
[--patch <ruta>.yml]                              (overlays opcionales CLI)
```

### Observación crítica sobre política global de sandbox

El archivo global `~/.dsh/cordis.patch.yml` (fuera del perfil) define actualmente:

```yaml
- id: sandbox-policy
  name: '@deepseek-ai/dsh-sandbox-policy'
  config:
    mode: workspace-write
    workspaceRoot: /home/merolhack/fl/dqro.mx
```

**Implicación:** aunque la UI muestra múltiples workspaces (`merolhack`, `freelancemexico`, `agent-orchestration-bench`, `xeon-nexus-sentinel`, `dqro.mx`, `Ungrouped`), la política global fija `workspaceRoot` en `/home/merolhack/fl/dqro.mx`. Al trabajar en `xeon-nexus-sentinel` u otros repositorios, validar con `--dump-config` que las escrituras respeten el workspace activo y no queden bloqueadas o mal acotadas.

---

## 4. Integración con LiteLLM en `web-0.3-test`

La entrada `id: llm-pi-ai` (`@deepseek-ai/dsh-llm-pi-ai`) en `~/.dsh/profiles/web-0.3-test/cordis.patch.yml` apunta al gateway local LiteLLM:

- `displayName`: `LiteLLM bench`
- `api`: `openai-completions`
- `baseURL`: `http://127.0.0.1:4000/v1`
- Autenticación: referenciada vía variable de entorno (`apiKeyEnv`), **nunca** escrita en texto plano.
- Timeouts: `streamIdleTimeoutMs: 1200000` y `timeoutMs: 1200000` (20 min).

| Model ID | Nombre visible | `contextWindow` | Notas |
| :--- | :--- | ---: | :--- |
| `qwen3-agent-no-think` | Qwen3 8B local | `8192` | Alineado con `Modelfile.8k` / RTX 4060 8 GB |
| `kimi-k3-pro-nvidia` | Kimi K3 Pro (NIM) | `131072` | Contexto largo vía NVIDIA NIM |
| `nemotron-super-vl-nvidia` | Nemotron Super VL (NIM) | `131072` | Multimodal / visión |
| `nemotron-lightning-nvidia` | Nemotron Lightning (NIM) | `131072` | Executor activo en `dsh-orchestrator` |
| `groq-gpt-oss-120b` | Groq gpt-oss-120b | `131072` | Capa gratuita con rate limits estrictos |
| `cohere-command-a-plus` | Cohere Command A+ free tier | `436000` | Nuevo en `web-0.3-test`; planner activo |

---

## 5. Referencia rápida de CLI y diagnóstico

```bash
# Iniciar UI web (por defecto abre navegador en Windows vía WSL2)
dsh --profile web-0.3-test

# Iniciar sin abrir navegador (ideal en sesiones SSH/automatizadas)
dsh --profile web-0.3-test --no-open

# Inspeccionar árbol compuesto efectivo (sin exponer secretos en commits)
dsh --profile web-0.3-test --dump-config

# Inspeccionar esquema JSON de configuración sin montar plugins
dsh --profile web-0.3-test --dump-config-schema

# Inspeccionar configuración por defecto sin cordis.patch.yml
dsh --profile web-0.3-test --dump-default-config

# Instalar/actualizar plugins en un perfil específico
dsh plugin --profile web-0.3-test add <paquete>
```

### Controles de higiene y seguridad
- Permisos `chmod 600` (`-rw-------`) ya aplicados en `~/.dsh/.credentials.yaml` y `~/.dsh/profiles/web-0.3-test/cordis.patch.yml`.
- **Nunca** versionar ni pegar en la wiki la URL con token efímero que imprime el arranque (`http://127.0.0.1:3080/?token=<REDACTED>`).
- Si se requiere exponer la UI más allá de `127.0.0.1`, seguir la guía [dsh-remote-connection-and-security.md](../concepts/dsh-remote-connection-and-security.md).


================================================================================
# FILE: wiki/systems/dsh-orchestrator-plugin.md
================================================================================

---
type: system
title: "Plugin dsh-orchestrator (@aiwayds/dsh-orchestrator 1.8.1)"
description: "Configuración, arquitectura planner-executor-review y riesgos operativos del plugin @aiwayds/dsh-orchestrator en el perfil web-0.3-test de DeepSeek Harness."
tags: [dsh-orchestrator, deepseek-harness, dsh, multi-agent, planner-executor, litellm, cordis]
created: 2026-12-19
updated: 2026-12-19
status: active
---

# Plugin `dsh-orchestrator` (`@aiwayds/dsh-orchestrator@1.8.1`)

Componente de orquestación multi-rol instalado en el perfil `web-0.3-test` de **DeepSeek Harness** (`0.3.0-rc.4`). Implementa un ciclo **planner → executor → review** con cambio de rol en la capa de loop, activable desde el selector de modelo (`dsh-orchestrator / orchestrator`) o con el comando `/orchestrator on`.

> Relacionado:
> - Entorno host y perfiles `dsh`: [deepseek-harness-dsh.md](deepseek-harness-dsh.md)
> - Runbook LiteLLM: [dsh-litellm-multi-provider.md](../runbooks/dsh-litellm-multi-provider.md)
> - Acceso remoto y seguridad: [dsh-remote-connection-and-security.md](../concepts/dsh-remote-connection-and-security.md)

---

## 1. Ficha técnica y dependencias

| Propiedad | Valor |
| :--- | :--- |
| Paquete | `@aiwayds/dsh-orchestrator` |
| Versión instalada | `1.8.1` |
| Repositorio upstream | `https://github.com/fan56/dsh-orchestrator` |
| ID de entrada Cordis | `dsh-orchestrator` |
| Visibilidad en UI | Menú lateral `Orchestrator` (plataforma `web`) |
| Inyección cliente | `dsh-client-ui-plugin-manager`, `dsh-client-ui-settings`, `dsh-client-connection`, `dsh-api-remotes` |
| Compatibilidad peer | `@deepseek-ai/cordis ~4.2.0`, `@deepseek-ai/dsh-* >=0.3.0-rc.1 <0.4.0`, `schemastery ^3.20.0` |

En `web-0.3-test`, la entrada `agent-default-model` redirige automáticamente las sesiones nuevas hacia este plugin:

```yaml
- id: agent-default-model
  name: "@deepseek-ai/dsh-agent-default-model"
  config:
    provider: dsh-orchestrator
    model: orchestrator
```

---

## 2. Arquitectura planner → executor → review

```text
[Prompt del usuario en Workspace]
            │
            ▼
  [Planner: litellm / cohere-command-a-plus]   (436K contextWindow)
  Descompone objetivos, genera plan y criterios
            │
            ▼
  [Executor: litellm / nemotron-lightning-nvidia]  (131K contextWindow)
  Ejecuta pasos/tool calls hasta completar tarea
            │
            ▼ (hasta maxReviewRounds: 2)
  [Review Loop]
  Evalúa resultados, errores (toolFailThreshold: 2) y cierre
```

### Persistencia dual observada

La configuración activa existe simultáneamente en dos archivos del perfil `web-0.3-test`:
1. `~/.dsh/profiles/web-0.3-test/cordis.patch.yml` (bloque `- id: dsh-orchestrator`, fuente autoritativa del árbol Cordis).
2. `~/.dsh/profiles/web-0.3-test/dsh-orchestrator.config.json` (espejo serializado JSON generado por la interfaz del plugin).

**Regla operativa:** si se edita manualmente `cordis.patch.yml`, verificar después que `dsh-orchestrator.config.json` y `dsh --profile web-0.3-test --dump-config` reflejen los mismos valores para evitar desincronización.

---

## 3. Parámetros configurados en `web-0.3-test`

| Parámetro | Valor actual | Significado y evaluación |
| :--- | :--- | :--- |
| `enabled` | `true` | Plugin activo al arrancar el perfil |
| `planner.provider` / `model` | `litellm` / `cohere-command-a-plus` | Ventana de `436,000` tokens (free tier); adecuado para planificación larga |
| `executor.provider` / `model` | `litellm` / `nemotron-lightning-nvidia` | Ventana de `131,072` tokens vía NIM; buena latencia para iteración |
| `combos` | `{}` | Sin combinaciones alternativas definidas |
| `executorStepCap` | `0` | Sin límite máximo de pasos por ejecución |
| `toolFailThreshold` | `2` | Umbral de fallos de herramienta antes de escalar/detener |
| `maxReviewRounds` | `2` | Máximo 2 rondas de revisión automática |
| `workspaceScoped` | `false` | Configuración global compartida entre todos los workspaces |
| `workspaces` | `{}` | Sin overrides específicos por repositorio |
| `plannerSkills` / `plannerExtraTools` | `[]` / `[]` | Sin skills ni tools extra asignados al planner |
| `quotaEnabled` | `false` | Control interno de cuotas desactivado |
| `askStyle` | `none` | Sin pausas interactivas de estilo pregunta |
| `parallelEnabled` | `false` | Ejecución estrictamente secuencial |
| `maxParallelTasks` | `3` | Tope reservado si se activa paralelismo |
| `taskTimeoutMs` | `300000` | Timeout de 5 minutos por tarea |
| `parallelFailurePolicy` | `continue` | Política prevista ante fallo en tareas paralelas |

---

## 4. Riesgos operativos y recomendaciones

1. **`executorStepCap: 0` + `quotaEnabled: false` con proveedores gratuitos:**
   Un bucle anómalo del ejecutor puede agotar rápidamente los límites diarios/minuto de capas gratuitas (Cohere free tier, NVIDIA NIM o Groq). Recomendación: evaluar un tope prudente (por ejemplo, `15–25` pasos) o activar seguimiento de cuotas en LiteLLM/observabilidad (ver [litellm-opentelemetry-jaeger-observability.md](litellm-opentelemetry-jaeger-observability.md)).
2. **`workspaceScoped: false` en entorno multi-repo:**
   Dado que `dsh` gestiona varios workspaces (`xeon-nexus-sentinel`, `freelancemexico`, `dqro.mx`, `agent-orchestration-bench`), habilitar `workspaceScoped: true` en el futuro permitiría asignar modelos o límites distintos según criticidad del repositorio.
3. **Paralelismo desactivado (`parallelEnabled: false`):**
   Correcto mientras se comparta cuota free-tier y se ejecute en modo de prueba `0.3.0-rc.4`; activar paralelismo incrementaría el riesgo de errores HTTP `429`.
4. **Cobertura de `toolFailThreshold: 2` y `taskTimeoutMs: 300000`:**
   Alineado con la política anti-hang del repositorio; ante fallos repetidos de herramientas (por ejemplo, `node-pty` sin script postinstall autorizado en npm 11), el ciclo corta tras 2 intentos en lugar de entrar en bucle indefinido.
5. **Dependencia de LiteLLM local:**
   Tanto planner como executor apuntan a `http://127.0.0.1:4000/v1`. Si LiteLLM no responde `200` en `/health/liveliness`, el orquestador fallará al iniciar turnos.


================================================================================
# FILE: wiki/systems/headless-pxe-netboot.md
================================================================================

---
title: "Arquitectura de Despliegue Headless PXE Netboot para HP ProLiant ML150 G6"
description: "Servidor PXE/TFTP/HTTP autonomo en Python para instalacion desatendida de AlmaLinux 9 en servidores sin monitor ni teclado."
category: "systems"
date: "2026-11-23"
status: "active"
tags: ["pxe", "netboot", "tftp", "http", "ipxe", "kickstart", "almalinux9", "headless"]
---

# Arquitectura de Despliegue Headless PXE Netboot

## 1. Contexto y Desafio Tecnico
El servidor **HP ProLiant ML150 G6** es un nodo de computo empresarial:
- Controlador de almacenamiento interno: HP Smart Array P410 / SAS-SATA con discos configurados.
- Sistema operativo preexistente en disco: **Windows Server 2008 R2 Enterprise**.
- Prioridad de arranque del BIOS: Da preferencia al disco duro interno sobre el arranque por red PXE.
- Sin monitor ni teclado USB externo conectado directamente al servidor (pantalla verificada por HDMI en TV mediante conversor VGA a HDMI con alimentacion USB).
- Medios disponibles en laptop: Grabadora externa USB **PHILIPS CDRW/DVD SCB5265 (Unidad E:)** y discos virgenes **CD-R (700 MB)**.

## 2. Estrategia de Arranque Hibrido: CD-R iPXE + Red Gigabit (PXE/HTTP)
Dado que la imagen oficial `AlmaLinux-9-boot.iso` pesa 1.55 GB y excede la capacidad fisica de un CD-R (700 MB maximo, requiere DVD):
1. Se emplea **iPXE ISO (`ipxe.iso`, ~9 MB)** grabada en el CD-R.
2. El BIOS del HP ProLiant ML150 G6 prioriza de fabrica la unidad lectora frontal DVD/CD sobre los discos duros internos.
3. El CD-R arranca iPXE en menos de 2 segundos sin requerir intervencion de teclado.
4. iPXE se comunica por el puerto inferior Gigabit (`1/Mgmt`) con el servidor autonomo en la laptop (`192.168.137.1:8000`).
5. Descarga `vmlinuz` (14.62 MB) e `initrd.img` (218.16 MB) por HTTP a 1 Gbps e inicia la instalacion desatendida via Kickstart (`ks.cfg`).

```text
[ Laptop Windows 11 ] (Gateway: 192.168.137.1)
  │  ├── Conexión Compartida (ICS): Enruta tráfico de Wi-Fi hacia Ethernet
  │  ├── Servidor HTTP (Puerto 8000): Sirve boot.ipxe, ks.cfg, vmlinuz e initrd.img
  │  ├── Servidor TFTP (Puerto 69): Sirve undionly.kpxe (iPXE)
  │  └── Servidor DHCP/ProxyDHCP (Puerto 67): Responde con opciones PXE dinámicas
  │
  ▼ (Cable Ethernet Gigabit - 1 Gbps)
[ HP ProLiant ML150 G6 ] (Puerto Inferior 1/Mgmt - NC107i Gigabit)
  1. BIOS PXE ROM solicita IP -> Recibe 192.168.137.50 y next-server=undionly.kpxe
  2. TFTP descarga undionly.kpxe en ~150 ms
  3. iPXE arranca -> Solicita DHCP con Opción 175
  4. DHCP detecta iPXE -> Entrega URL http://192.168.137.1:8000/boot.ipxe
  5. iPXE descarga vmlinuz (~15 MB) e initrd.img (~228 MB) por HTTP a 1 Gbps (~2-3 seg)
  6. Anaconda inicia en modo texto desatendido leyendo ks.cfg
  7. Instalación automatizada completa de AlmaLinux 9 y reinicio con OpenSSH activo
```

## 3. Resolucion del Bucle Infinito de iPXE
Para evitar que el cliente iPXE descargue cíclicamente su propio binario en entornos headless, el servidor DHCP implementa discriminación por cabeceras RFC 2132 / RFC 3925:
- **Cliente BIOS Estándar (Sin Opción 175):** Se le entrega `undionly.kpxe` vía TFTP.
- **Cliente iPXE (Con Opción 175 o User-Class 'iPXE'):** Se le entrega la directiva HTTP directa `http://192.168.137.1:8000/boot.ipxe`.

## 4. Parametros Kickstart (ks.cfg) para Operacion Headless
- Modo texto estricto (`text`, `skipx`).
- Aceptación automática de licencia (`eula --agreed`).
- Particionamiento automático MBR/BIOS (`bootloader --location=mbr`, `clearpart --all --initlabel`, `autopart --type=plain`).
- Red por DHCP en enlace activo (`network --bootproto=dhcp --device=link --activate --onboot=yes`).
- Contraseña de root preconfigurada (`rootpw --plaintext [REDACTED]`).
- SSH habilitado automáticamente (`services --enabled="sshd"`).
- Reinicio automático al terminar (`reboot`).

## 5. Pruebas de Diagnóstico y Resultados de Campo con el Servidor (Noviembre 2026)

Durante las sesiones de laboratorio y pruebas en vivo con el HP ProLiant ML150 G6 se ejecutaron y validaron los siguientes componentes:

### 5.1 Diagnóstico de Video y Descubrimiento del Estado del Servidor
- **Prueba:** Conexión del puerto VGA trasero hacia TV mediante adaptador activo VGA a HDMI.
- **Resultado:** El convertidor activo requería alimentación externa de 5V micro-USB para energizar el circuito analógico-digital. Al energizarlo por USB, la señal de video apareció de forma inmediata.
- **Hallazgo:** La pantalla reveló que el servidor tiene preinstalado **Windows Server 2008 R2 Enterprise** en un arreglo SAS RAID administrado por la controladora **HP Smart Array P410**.

### 5.2 Pruebas de Red y Sondeo DHCP/ICS
- **Entorno:** Conexión compartida a Internet (ICS) en Windows 11 sobre el segmento `192.168.137.0/24` (laptop como Gateway en `192.168.137.1`).
- **Scripts de Diagnóstico con Timeouts Estrictos (Mandato 6):**
  - `scripts/scan-ics-range.ps1`: Escaneo paralelo de direcciones IP en la subred ICS.
  - `scripts/detect-ilo.ps1`: Sondeo de puertos HTTP (80) y HTTPS (443) para identificar la interfaz HP iLO 100i con timeout de 2 segundos por nodo.
  - `scripts/monitor-hp-ip.ps1`: Monitoreo continuo de solicitudes ARP y asignaciones de IP para el servidor.
  - `scripts/check-dhcp-leases.ps1`: Inspección de concesiones de red emitidas por ICS.
  - `scripts/sniff-broadcasts.ps1` y `scripts/sniff-ports.ps1`: Captura no bloqueante de tramas DHCP UDP 67/68 y TFTP UDP 69.
- **Conclusión de Red:** El servidor físico no realizaba broadcast DHCP PXE durante el encendido debido a que la secuencia de arranque del BIOS priorizaba el disco duro interno Smart Array P410.

### 5.3 Implementación y Verificación del Servidor PXE Autónomo
- **Componente:** `scripts/headless_pxe_server.py` implementado en Python estándar sin dependencias externas pesadas.
- **Servicios Integrados:**
  - Servidor DHCP/ProxyDHCP en puerto UDP 67.
  - Servidor TFTP en puerto UDP 69 sirviendo `undionly.kpxe`.
  - Servidor HTTP en puerto TCP 8000 sirviendo `boot.ipxe`, `ks.cfg`, `vmlinuz` (14.62 MB) e `initrd.img` (218.16 MB).
- **Control de Bucle:** Discriminación de Opción 175 verificada para entrega directa del script de arranque HTTP al detectar clientes iPXE.
- **Lanzador Rápido:** Creación de `iniciar-servidor-pxe.bat` para ejecución en Windows 11 con elevación de privilegios de red.

### 5.4 Grabación Desatendida de iPXE en CD-R
- **Desafío:** Imposibilidad de grabar el ISO completo de AlmaLinux 9 (1.55 GB) en un CD-R virgen (700 MB) y ausencia de teclado físico USB conectado al servidor para cambiar el orden de arranque en el BIOS.
- **Solución:** Grabación de la imagen ultraligera `ipxe.iso` (9 MB) en CD-R.
- **Herramienta:** Creación de `scripts/burn-iso.ps1`, automatizando `C:\Windows\System32\isoburn.exe /Q E: C:\Users\lenin\pxeboot\ipxe.iso` sobre la unidad óptica externa PHILIPS CDRW/DVD SCB5265 (Unidad E:).
- **Resultado:** Grabación de pistas finalizada exitosamente con código de salida 0, lista para ser leída por la lectora frontal del servidor y conectar por Gigabit al servidor PXE de la laptop.

### 5.5 Diagnóstico de Beeps del BIOS, Arreglo SAS y Validación de Hardware
- **Comportamiento con Discos Extraídos (2 Beeps Cortos):**
  - Al extraer las dos charolas de discos SAS frontales hacia afuera para evitar el inicio de Windows Server, la controladora Smart Array P410 emitió 2 beeps cortos y pausó el POST en la advertencia `1785-Slot X Drive Array - Drive(s) Not Detected (Press F1 to continue)`.
  - Sin confirmación, el servidor se mantuvo esperando en pausa preventiva.
- **Comportamiento con Discos Reinsertados (1 Beep Corto):**
  - Al reinsertar y bloquear las dos charolas de discos SAS (450 GB 15K RPM HP Spare 517352-001) y reiniciar, el servidor emitió un único beep corto (POST exitoso y saludable).
  - El BIOS reconoció 8192 MB (8 GB) limpios en las ranuras primarias blancas `DIMM2A` y `DIMM4B` con módulos Micron/IBM DDR3 ECC Registered.

### 5.6 Configuración del BIOS Setup y Bloqueo Definitivo de Windows
- **Acceso a Setup de Firmware:** Entrada interactiva confirmada con tecla **`F10`** (o `Supr` / Delete).
- **Parámetros Validados:**
  - Placa Base: HP ProLiant ML150 G6, ROMID 021, ROM Revision 01/18/2011.
  - Procesador: Intel Xeon E5504 @ 2.00GHz (1 procesador físico, 4 cores).
  - Red Onboard: MAC `44:1E:A1:6E:D2:E4` (HP NC107i / Broadcom MBA v11.0.8).
  - Prioridad de Arranque USB: `USB Device Boot Priority: [High]`.
- **Orden de Arranque Establecido (Pestaña Boot):**
  - `1st Boot Device:` **`[CD/DVD]`**
  - `2nd Boot Device:` **`[Network:MBA v11.0.]`**
  - `3rd Boot Device:` **`[Disabled]`** (📌 Deshabilitación total de `[Hard Drive]`).
- **Efecto de Bloqueo:** El sistema preexistente Windows Server 2008 R2 Enterprise (dominio gubernamental `gppan.senado.gob.mx\administrador`) queda 100% inhabilitado para arrancar.
- **Estado de Halt y Señal de Vídeo:** Al fallar la lectura del CD y agotarse los intentos de PXE, el BIOS ejecuta un ciclo de Halt / Boot Failure. La controladora gráfica Matrox G200e desconecta la sincronización VGA analógica, provocando que el conversor activo muestre en la TV LG el mensaje de **"Sin señal"**.

### 5.7 Refactorización del Servidor PXE Autónomo (Subnet Directed Broadcast)
- **Diagnóstico del Fallo de Negociación DHCP:**
  - En Windows 11 con múltiples interfaces activas (Wi-Fi + Ethernet Realtek + adaptadores virtuales VMware/WSL), los paquetes dirigidos a la dirección de difusión universal `255.255.255.255:68` son enrutados por el kernel hacia la interfaz con la ruta predeterminada (Wi-Fi), impidiendo que el cliente en el enlace directo Ethernet reciba el `DHCPOFFER`.
  - La inclusión de la Opción DHCP 60 (`PXEClient`) en el puerto 67 instruye al cliente PXE a ignorar el `bootfile` y buscar un ProxyDHCP externo en el puerto 4011.
- **Correcciones Implementadas en `headless_pxe_server.py`:**
  1. **Subnet Directed Broadcast:** Se transmite tanto a `192.168.137.255:68` como a `255.255.255.255:68`, garantizando la salida física del paquete por la NIC Ethernet local.
  2. **Depuración de Opción 60:** Eliminación de la Opción 60 en las respuestas del puerto 67, permitiendo que la ROM Broadcom MBA v11.0 tome el `bootfile` (`undionly.kpxe`) y la IP TFTP (`192.168.137.1`) de forma directa y unificada.
  3. **Multi-Socket Binding:** Enlace concurrente en `192.168.137.1:67/4011/69` y `0.0.0.0:67/4011/69` con hilos dedicados para TFTP y HTTP.

### 5.8 Resolución de Error SSL por Reloj de BIOS y Despliegue de BaseOS
- **Incidente de Certificados No Válidos (`curl: (60) SSL certificate problem`):**
  - Al iniciar el ramdisk Anaconda y cargar `dracut-initqueue`, la descarga de la imagen del instalador (`stage2`) falló repetidamente contra `https://repo.almalinux.org/...`.
  - Causa Raíz: El reloj en tiempo real (RTC) del servidor HP se encontraba en `Tue 01/18/2011` debido a la pila de BIOS agotada. Para las herramientas criptográficas modernas en 2011, los certificados SSL/TLS emitidos en 2025/2026 figuran con fecha futura (`certificate is not yet valid`).
- **Remediación en Tiempo Real en `boot.ipxe` y `ks.cfg`:**
  - Redirección del origen de paquetes a protocolo HTTP plano: `http://repo.almalinux.org/almalinux/9/BaseOS/x86_64/os/`.
  - Incorporación de parámetros de bypass de verificación en la línea de comando del kernel y Kickstart: `inst.noverifyssl` y `--noverifyssl`.
- **Resultado del Despliegue en Vivo:**
  - Descarga exitosa de `vmlinuz` (14 MB), `initrd.img` (218 MB), `boot.ipxe` y `ks.cfg` por HTTP local en el puerto 8000.
  - Activación del framebuffer de consola Matrox G200e (`mgag200drmfb`) en resolución de 128×48 caracteres.
  - Transferencia ininterrumpida de más de 1.4 GB de paquetes RPM base mediante la conexión compartida ICS de la laptop a velocidades de ~12 MB/s, procediendo al particionado desatendido del arreglo Smart Array P410 (`/dev/sda`).

### 5.9 Despacho de Arranque Multi-Opción con Fallback a Disco SAS (`sanboot 0x80`)
- **Desafío:** Pérdida recurrente de configuración en NVRAM del BIOS (batería CR2032 agotada) que revierte el equipo a los valores de fábrica de 2011, provocando bucles si el usuario no interviene en menos de 1 segundo en el menú BBS.
- **Solución iPXE:** Transformación de `boot.ipxe` en un menú selectivo con timeout de 3 segundos:
  - Opción por defecto: `sanboot --no-describe --drive 0x80` (ejecuta INT 13h directo sobre el MBR de la controladora Smart Array P410).
  - Opciones secundarias: Modo Rescate de Linux por red (`inst.rescue`) y Reinstalación desatendida Kickstart (`:reinstall`).
- **Resguardo y Versionado Oficial:** Copia de respaldo en `boot.ipxe.installer-backup` e incorporación de toda la suite de arranque (`headless_pxe_server.py`, `ks.cfg`, `boot.ipxe`) dentro del repositorio rastreado por Git en `server/pxe/` (Commit `39d8342`).

### 5.10 Vía B: Arquitectura de Red de Dos Fases (inst.stage2) y Mitigación de Triple Fault
- **Diagnóstico del Reinicio Temprano (Triple Fault en Modo Real BIOS):**
  - Durante las pruebas con los 8 GB RDIMM Micron estabilizados, la transferencia por red de `vmlinuz` (15 MB) e `initrd.img` (228 MB) culminó en exactamente 5 segundos a 1 Gbps (243 MB entregados).
  - Sin embargo, a los 35-45 segundos el servidor experimentó un reinicio automático de hardware.
  - Causa Raíz 1: En los kernels modernos de RHEL 9 / AlmaLinux 9 (Linux 5.14+), el parámetro heredado de 16 bits `vga=normal` se encuentra completamente deprecado; al intentar invocar la llamada de selector de vídeo de BIOS en modo real, el kernel falla y dispara una excepción de CPU.
  - Causa Raíz 2: La BIOS AMI 2011 opera en modo real de 16-bit al despachar llamadas iPXE/UNDI; la descompresión en memoria contigua de un ramdisk de 228 MB (que en memoria alcanza 700+ MB) colisiona con el área EBDA y buffers de la Smart Array P410.
- **Implementación de la Vía B (Arranque Desatendido 100% Red Oficial):**
  - **Parámetro Obligatorio `inst.stage2`:** Se sustituye `inst.repo` por `inst.stage2=http://repo.almalinux.org/almalinux/9/BaseOS/x86_64/os`, permitiendo a Dracut montar dinámicamente el entorno de Anaconda por streaming HTTP sin saturar la memoria baja.
  - **Depuración de Parámetros de Pantalla:** Se purga `vga=normal` y se fija `nomodeset inst.text console=tty0 console=ttyS0,115200n8`, estabilizando el conversor VGA a HDMI de la GPU Matrox MGA G200e.
  - **Alineación de Kickstart:** `selinux --permissive` y sincronización con `chronyd` para desacoplar el arranque del desfase temporal de la pila de litio agotada.
## 6. Culminación Exitosa del Ciclo de Despliegue y Arranque SAS

La arquitectura en dos fases (Vía B con `inst.stage2` oficial) resolvió de forma definitiva el límite de ramdisk de 228 MB en Legacy BIOS:
1. **Fase de Instalación:** Anaconda completó el particionado de discos SAS de 15,000 RPM, descargó 1.4 GB de paquetes RPM base por Gigabit y configuró OpenSSH y NTP antes del reinicio.
2. **Fase de Producción:** Con la opción predeterminada `local_sas` (`sanboot --no-describe --drive 0x80`) en `boot.ipxe`, el servidor arranca de forma autónoma desde el almacenamiento SAS local.
3. **Acceso Operativo:** Puerto SSH 22 disponible en `192.168.137.50` con credencial `root` / `[REDACTED]`.


================================================================================
# FILE: wiki/concepts/unified-remote-ai-agent-stack.md
================================================================================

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


================================================================================
# FILE: wiki/concepts/dual-mcp-governance-ollama-and-nvidia.md
================================================================================

# Gobernanza Dual de Inferencia Secundaria (Ollama Local vs NVIDIA NIM) e Indexación de Código

---
title: Gobernanza Dual de Inferencia Secundaria (Ollama Local vs NVIDIA NIM) e Indexación de Código
type: concept
tags: [governance, mcp, ollama, nvidia-nim, codebase-memory, graph-indexing, security]
created: 2026-11-27
updated: 2026-12-08
status: stable
---

## 1. Resumen Ejecutivo

En el desarrollo de software agéntico dentro de **Antigravity IDE**, la delegación de tareas a modelos secundarios debe equilibrar tres factores críticos: **privacidad absoluta de datos**, **velocidad de inferencia** y **fidelidad técnica (cero alucinaciones)**.

Este documento formaliza la directiva operativa de **gobernanza dual de servidores MCP** implementada en el repositorio `xeon-nexus-sentinel`. Establece los límites y casos de uso estrictos para alternar entre el servidor local **`ollama-local`** y el servidor cloud **`nvidia-nim`**, así como el mandato imperativo de indexación continua del grafo semántico mediante **`codebase-memory`**.

---

## 2. Los Dos Servidores MCP y sus Roles Operativos

```text
                                 [ Agente Antigravity IDE ]
                                             │
                                             ▼
                          [ ai-router: delegar_ia(prompt, task_type, sensitive) ]
                                             │
             ┌───────────────────────────────┼───────────────────────────────┐
             ▼                               ▼                               ▼
   [ Secretos / Offline ≤ 1.5 KB ] [ Copy / Docs / Boilerplate ]   [ Arq / P0–P3 / Visión ]
             │                               │                               │
             ▼                               ▼                               ▼
   [ MCP: ollama-local ]           [ MCP: groq-cloud ]             [ MCP: nvidia-nim ]
   - Motor: qwen3:8b-agent         - Motor: openai/gpt-oss-120b    - Motor: lightning / super_vl
   - Modo: offline_only=True       - Fallback: nvidia-nim          - Contexto: hasta 1M (Kimi)
   - Política: fail-closed         - Uso: tareas sin secretos      - VRAM local: 0 MB
```

### 2.1. Punto de Entrada Único (`ai-router`) y Servidor MCP `ollama-local`
* **Punto de entrada:** `ai-router` → `delegar_ia(prompt, task_type, sensitive)` enruta automáticamente al proveedor adecuado según tipo de tarea y sensibilidad.
* **Herramienta local:** `consultar_modelo_local(prompt: str)`
* **Mecanismo:** Ejecuta el modelo local **`qwen3:8b-agent`** vía `/api/chat` (`think: false`, `offline_only=True`, **fail-closed** sin fallback a nube) en `http://localhost:11434`, con límite estricto de `≤ 1.5 KB` para prompts de secretos/offline. (`gemma4:cloud` fue retirado por Ollama Cloud — HTTP 402 — y `qwen3:8b-8k` quedó reemplazado por `qwen3:8b-agent`).
* **Casos de Uso Obligatorios:**
  1. **Operación Offline:** Cuando la máquina no dispone de conexión a internet o se trabaja en redes restringidas.
  2. **Procesamiento de Secretos y Credenciales:** Análisis de archivos de entorno (`.env`), claves privadas SSH, tokens JWT, hashes criptográficos o información fiscal que bajo ninguna circunstancia debe salir de la máquina local.
  3. **Lógica de Dominio Confidencial:** Código propietario o propiedad intelectual sensible.

### 2.2. Servidor MCP `nvidia-nim` (Alto Rendimiento, Visión y Contexto Masivo)
* **Herramientas:** `consultar_modelo_nvidia(prompt: str, modelo: str)` y `analizar_imagen_nvidia(image_path: str, question: str)`
* **Mecanismo:** Conexión HTTPS segura directa al endpoint `https://integrate.api.nvidia.com/v1` consumiendo modelos empresariales mediante `NVIDIA_API_KEY`.
* **Casos de Uso Obligatorios:**
  1. **Velocidad y Eficiencia:** Respuestas más del doble de rápidas (~2 a 4 segundos frente a ~30 segundos en local), liberando la GPU RTX 4060 (0 MB de VRAM consumida).
  2. **Criterio Técnico y Factual:** Evita alucinaciones sobre arquitecturas complejas, límites de cuotas de APIs en la nube y modelos de tarificación (donde modelos locales pequeños suelen equivocarse).
  3. **Visión Multimodal de Alta Fidelidad:** Análisis de capturas de pantalla, diagramas de arquitectura y mockups mediante **Nemotron Super VL (120B)**, erradicando los falsos reconocimientos morfológicos de los VLMs de 8B.
  4. **Ventanas de Contexto Masivas:** Procesamiento de bases de código completas o volcados de logs extensos mediante **Moonshot Kimi K3.1 Pro (1,048,576 tokens de contexto)**.

---

## 3. Matriz de Decisión para Agentes de IA

| Escenario / Tarea | Servidor MCP Obligatorio | Razón Técnica |
| :--- | :--- | :--- |
| **Auditoría de `.env` o credenciales** | `ollama-local` (`qwen3:8b-agent`) | Garantía de aislamiento total (`offline_only=True`, fail-closed, ≤ 1.5 KB). |
| **Generación de docstrings / copy / wiki sin secretos** | `groq-cloud` (`openai/gpt-oss-120b` / `gpt-oss-20b`) | Máxima velocidad en LPU, fallback único a `nvidia-nim` (`lightning`). |
| **Generación de docstrings y formatters offline** | `ollama-local` (`qwen3:8b-agent`) | Operación autónoma sin dependencia de red (≤ 1.5 KB). |
| **Análisis de capturas de pantalla / UI** | `nvidia-nim` (`super_vl`) | Nemotron 120B evita alucinaciones visuales. |
| **Consultas sobre APIs Cloud, cuotas y límites** | `nvidia-nim` (`lightning`) | Razonamiento estricto y factual sin inventar datos. |
| **Arquitectura, priorización P0–P3 y archivos > 10K tokens** | `nvidia-nim` (`lightning` / `kimi`) | Razonamiento profundo y contexto masivo sin VRAM local. |

---

## 4. Mandato Estricto de Codebase Memory (Auto-Indexación)

El grafo de conocimiento de código (`codebase-memory`) es la fuente primaria de verdad para navegación arquitectónica, superando el escaneo ciego por texto plano (`grep` o `find`).

### 4.1. Verificación Previa Obligatoria
Antes de iniciar cualquier exploración estructural en el repositorio:
1. El agente debe verificar si el proyecto está registrado e indexado (`list_projects` / `index_status`).
2. **Si el proyecto no está indexado:** Es MANDATORIO invocar `index_repository` antes de responder o realizar cambios de código.
3. **Tras cambios en código:** Al añadir, renombrar o refactorizar archivos, es obligatorio ejecutar `index_repository` para refrescar nodos y aristas (LSP, llamadas y tipos).

### 4.2. Jerarquía de Descubrimiento de Código
1. `search_graph` — Búsqueda de clases, métodos, endpoints y variables por patrón regex.
2. `trace_path` — Trazado de llamadas entrantes (*inbound*) o salientes (*outbound*).
3. `get_code_snippet` — Lectura de la definición exacta de un símbolo.
4. `detect_changes` — Impacto semántico de archivos modificados respecto a HEAD.
5. `grep`/`read_file` — Únicamente como fallback para literales de texto, scripts shell o configuraciones no analizadas por LSP.

### 4.3. Regla de Rutas POSIX en WSL (Prevención de Crash del Worker)
- **Causa raíz:** El servidor MCP `codebase-memory` corre dentro de **WSL (Ubuntu 20.04 / Linux)**, mientras que el host IDE en Windows expone el workspace mediante rutas UNC (`\\wsl.localhost\ubuntu-20.04\...`).
- **Síntoma del error:** Invocar `index_repository` con una ruta UNC de Windows provoca `Indexing worker crashed on a file` (`exit_nonzero`), e invocar `index_status` con un nombre corto no canónico (`xeon-nexus-sentinel`) devuelve `project not found or not indexed`.
- **Directiva obligatoria:**
  1. Consultar `list_projects` para confirmar el nombre canónico registrado.
  2. Pasar **siempre** la ruta **POSIX** `/home/merolhack/fl/xeon-nexus-sentinel` en `index_repository(repo_path=...)`.
  3. Pasar **siempre** el identificador canónico `home-merolhack-fl-xeon-nexus-sentinel` en `index_status(project=...)`, `search_graph(project=...)`, `trace_path` y `get_code_snippet`.


================================================================================
# FILE: wiki/concepts/token-orchestration-and-budget.md
================================================================================

---
type: concept
title: "Orquestación Eficiente de Tokens, Cuotas y Contexto Mínimo"
description: "Matriz de asignación por categoría, bloques de contexto por stack, fallback único ante 429/529, telemetría JSONL con alerta al 20% y extracción granular"
tags: [orchestration, tokens, budget, telemetry, codebase-memory, mcp]
created: 2026-12-02
updated: 2026-12-08
---

# Orquestación Eficiente de Tokens, Cuotas y Contexto Mínimo

## 1. Matriz de Asignación por Categoría

| Categoría | Proveedor / Modelo Primario | Fallback Único (`429/529`) | Regla de Control |
| :--- | :--- | :--- | :--- |
| `arquitectura` | `nvidia:moonshotai/kimi-k3.1-pro` | `nvidia:lightning` → `groq:gpt-oss-120b` → coordinador | Máx. 1 planificación + 1 revisión final |
| `edicion_codigo` | `nvidia:nvidia/nemotron-3.5-lightning-30b-a3b` | `groq:gpt-oss-120b` → `ollama-local` | Tope de 6 ciclos edición/test |
| `boilerplate` | `groq:openai/gpt-oss-120b` | `groq:qwen` → `ollama-local` | 1 artefacto = 1 llamada |
| `secretos_offline` | `ollama-local` (`qwen3:8b-agent`, `offline_only=True`, ≤ 1.5 KB) | Ninguno (fail-closed, healthcheck `:11434`) | Nunca enviar a nube |
| `vision` | `nvidia:nvidia/nemotron-3.5-super-vl-120b-a12b` | `nvidia:lightning` → coordinador | 0 MB VRAM local |
| `navegacion` | `nvidia:nvidia/nemotron-3.5-lightning-30b-a3b` | `groq:openai/gpt-oss-120b` → `ollama-local` | Enrutado económico (P3.2) |
| `auditoria` | `codebase-memory` + `groq-cloud` | `ollama-local` | Verificar en grafo antes de leer |
| `documentacion_wiki` | Ejecutor económico (`groq` / `lightning`) | `ollama-local` | Revisión final por coordinador |

---

## 2. Bloques de Contexto Mínimo por Stack

Implementado en `ollama-agent/app/providers.py` (`build_minimal_context_block(stack)`):

- **Común:** Sin secretos hardcodeados; sin LaTeX; salida directa sin preámbulo ni bloque de pensamiento; 1 artefacto por llamada; diff mínimo; tests antes de refactor.
- **`nodejs`:** Node.js v20+; respeta ESM o CommonJS detectado; sin dependencias npm nuevas; timeout 8s; fetch nativo + AbortController.
- **`python`:** Python 3.11+; type hints; respeta poetry/pip detectado; pytest/unittest para tests; sin dependencias nuevas; timeouts explícitos; sin prints de depuración.
- **`wordpress`:** PHP 8+; estándares WordPress; no editar core; usar hooks/filtros; nonces y sanitización/escape obligatorios; WP-CLI para operaciones; no SQL directo sin `prepare()`.
- **`otro`:** Declara convenciones detectadas antes de generar código; si faltan, pide confirmación.

---

## 3. Telemetría JSONL, Cuotas y Extracción Granular

- **Registro unificado:** Tanto `ollama-agent/app/telemetry.py` como `mcp_telemetry.py` registran en `%LOCALAPPDATA%\Xeon-Nexus-Sentinel\logs\agent-telemetry.jsonl`: `timestamp`, `category`, `provider`, `model`, `calls`, `est_in_tokens`, `est_out_tokens`, `retries`, `truncated`, `duration_ms`, `status`, `quota_remaining_pct`, `quota_alert`, `stack` y `has_line_range`.
- **Resumen y alerta al 20%:** Si `quota_remaining_pct <= 20.0`, se activa `quota_alert: true`. El endpoint autenticado `GET /api/telemetry/summary` expone el resumen de los últimos 7 días (`by_provider`, `by_category`, `quota_alert_active`) para el Dashboard.
- **Auditoría semanal y CI:** `scripts/audit-telemetry.py` (Python stdlib, solo lectura) genera el informe semanal en `wiki/synthesis/`. La suite de `ollama-agent` (`20/20`) y `scripts/scan-secrets.sh repo` se validan automáticamente en `.github/workflows/ollama-agent-ci.yml`.
- **Extracción granular (`ollama-agent/app/projects.py`):** Los archivos adjuntos admiten sufijo `#L<inicio>-L<fin>` (ej. `app/main.py#L10-L45`), permitiendo consultar primero `codebase-memory` (`search_graph`, `get_code_snippet`) y enviar únicamente el rango necesario sin desperdiciar tokens en archivos completos.
- **Punto de entrada único (`ai-router`) y gobernanza operativa:** Delegar tareas mecánicas mediante `ai-router` → `delegar_ia(prompt, task_type, sensitive)` (`groq-cloud` `openai/gpt-oss-120b`/`20b` para copy/docs/diffs sin secretos con fallback `nvidia-nim` `lightning`; `nvidia-nim` `lightning`/`super_vl` para arquitectura P0–P3/visión; `ollama-local` `qwen3:8b-agent` `offline_only=True` fail-closed ≤ 1.5 KB para secretos u offline).
- **Control de historial y anti-quoting WSL:** 1 sola fase por conversación (handoff ≤ 2 KB + `/compact` o conversación nueva al cambiar de fase). En PowerShell 5.1 → WSL, prohibido pasar comillas dobles anidadas o pipes `|` inline en `wsl.exe -- bash -c`; usar scripts dedicados como `scripts/mcp_budget_ledger.py` (`npm run ops:ledger`) y `scripts/clean_ntfs_zones.py` (`npm run ops:clean-ntfs`).


================================================================================
# FILE: wiki/concepts/hybrid-ai-and-crypto-synergy.md
================================================================================

---
type: concept
title: "Arquitectura Híbrida: Laptop NVIDIA RTX 4060 + Servidor HP ProLiant 24/7"
description: "Sinergia distribuida de cómputo entre la estación de trabajo Windows 11 con GPU Ada Lovelace y el servidor AlmaLinux 9 headless para IA y Criptomonedas"
tags: [hybrid-architecture, rtx-4060, xeon-e5504, distributed-ai, llama-rpc, depin, crypto-orchestrator, denet-storage]
created: 2026-11-26
updated: 2026-11-26
---

# Arquitectura Híbrida: Laptop NVIDIA RTX 4060 + Servidor HP ProLiant 24/7

## 1. Fundamento de la Sinergia Híbrida
El ecosistema combina dos perfiles de hardware complementarios unidos por un **enlace físico Gigabit directo de 1 Gbps con latencia sub-milisegundo (< 0.3 ms)**:
1. **La Laptop (THUNDEROBOT ZERO):** Computador de alta potencia interactiva con Intel Core i9-13900HX (24C/32T, 36MB L3), 32 GB DDR5 y GPU dedicada **NVIDIA GeForce RTX 4060 (8 GB VRAM GDDR6, Compute 8.9)**.
2. **El Servidor (HP ProLiant ML150 G6):** Nodo de infraestructura empresarial continuo con Intel Xeon E5504, 8 GB DDR3 ECC Registered, controlador Smart Array P410 y discos SAS de 15,000 RPM en RAID (340 GB libres en `/home`).

```text
[ LAPTOP THUNDEROBOT ZERO ] (192.168.137.1)
  ├── CPU: i9-13900HX (24C / 32T, AVX2, VNNI)
  ├── RAM: 32 GB DDR5-5600 MT/s
  └── GPU: NVIDIA RTX 4060 (8 GB GDDR6 Ada Lovelace)
         │
         │  ◄── Enlace Ethernet Gigabit 1 Gbps (Latencia < 0.3 ms) ──►
         ▼
[ SERVIDOR HP PROLIANT ML150 G6 ] (192.168.137.50)
  ├── CPU: Intel Xeon E5504 (Nehalem, SSE4.2)
  ├── RAM: 8 GB DDR3 ECC Micron RDIMM
  └── SAS: Smart Array P410 (RAID SAS 15K RPM, 340 GB /home)
```

---

## 2. Sinergia en Inteligencia Artificial (IA Híbrida Distribuida)

### A. Reparto de Roles y Tareas de IA
| Carga de Trabajo | Nodo Óptimo | Justificación Técnica |
| :--- | :--- | :--- |
| **Generación Interactiva Rápida (50–90 tok/s)** | **Laptop (RTX 4060 GPU)** | Los Tensor Cores de 4ª generación en Ada Lovelace procesan modelos 7B–8B (Llama-3.1-8B, Qwen2.5-7B) en Q4_K_M o FP8 a velocidades interactivas instantáneas. |
| **Generación de Embeddings Vectoriales** | **Laptop (RTX 4060 GPU)** | La GPU procesa lotes masivos de texto a alta velocidad usando modelos como `bge-m3` o `nomic-embed-text`. |
| **Base de Datos Vectorial y RAG Continuo** | **Servidor HP (AlmaLinux 9)** | Aloja la base de datos vectorial (Qdrant, ChromaDB, PGvector) en `/home`. Permite que la base de conocimiento esté siempre en línea sin gastar memoria de la laptop. |
| **Inferencia Distribuida (llama.cpp RPC)** | **Laptop (GPU) + Servidor (RAM)** | Para modelos de 14B a 32B que exceden los 8 GB de la GPU: la laptop ejecuta capas en VRAM y descarga el resto hacia la RAM del servidor vía `rpc-server`. |
| **Agentes Autónomos y Scraping Nocturno** | **Servidor HP (Headless)** | Tareas programadas de análisis web, clasificación de archivos o resúmenes periódicos corren 24/7 en segundo plano sin drenar la batería de la laptop. |

### B. Inferencia Distribuida con `llama.cpp` RPC
1. **En el Servidor HP ProLiant (`192.168.137.50`):**
   Se ejecuta el binario `rpc-server` en el puerto 50052, exponiendo los 7.0 GiB de RAM libres para hospedar tensores del modelo:
   ```bash
   /home/llama.cpp/build/bin/rpc-server -p 50052 -H 0.0.0.0
   ```
2. **En la Laptop (`192.168.137.1`):**
   `llama-cli` o `llama-server` compila con aceleración CUDA completa y divide el modelo:
   ```bash
   llama-server -m models/Qwen2.5-14B-Instruct-Q4_K_M.gguf -ngl 24 --rpc 192.168.137.50:50052
   ```
   * Las primeras 24 capas se aceleran a máxima velocidad en la RTX 4060 (8 GB VRAM) y las capas restantes se computan en la RAM del servidor HP a través del enlace Gigabit.

---

## 3. Sinergia en Criptomonedas, DePIN y Almacenamiento Descentralizado

### A. Reparto de Responsabilidades Cripto
* **Laptop (Estación de Operación Segura e Interfaz):**
  * Gestión de claves privadas, billeteras frías/calientes (Metamask, Rabby), interfaces de usuario Web3 y dashboards de monitoreo.
  * No apta para tareas 24/7 (el desgaste de ventiladores, consumo térmico y el espacio libre limitado en el SSD NVMe de ~23 GB desaconsejan alojar nodos masivos).
* **Servidor HP ProLiant (Worker Desatendido 24/7):**
  * Hardware empresarial diseñado para operar 365 días al año sin descanso.
  * Los discos SAS mecánicos de 15,000 RPM soportan ciclos continuos de lectura/escritura sin degradación de celdas flash.

### B. Despliegue de DeNet Storage y Almacenamiento Descentralizado
* **Ventaja Crítica:** La laptop tiene solo ~23 GB libres en su NVMe, lo que imposibilita almacenar datos de terceros. El servidor dispone de **340 GB libres en `/home`**.
* **Arquitectura:**
  * Se asignan **200 GB a 250 GB** del arreglo SAS en el servidor HP para el nodo *Datakeeper* de **DeNet Storage** mediante un contenedor Docker.
  * La laptop administra y monitorea el nodo a través de la red local, recibiendo las recompensas en su wallet sin ocupar espacio en su disco local.

### C. Redes DePIN y Automatización de Nodos
1. **Compartición de Ancho de Banda (Grass Network):** El servidor corre el nodo Docker de Grass 24/7 conectado al enlace ICS de la laptop o router, generando puntos continuos.
2. **Bots de Trading y Arbitraje DeFi:** Scripts en Python en el servidor HP monitorizan pares de liquidez o ejecutan órdenes de compra/venta programadas las 24 horas del día.
3. **Proxy RPC Privado:** El servidor cachea llamadas RPC hacia redes EVM y Solana, proporcionando a la laptop consultas instantáneas sin sufrir bloqueos por límites de peticiones (*rate-limits*) de proveedores públicos.


================================================================================
# FILE: wiki/concepts/ollama-vram-cold-load-timeouts.md
================================================================================

---
type: concept
title: "Latencia por Carga Fría en VRAM (Ollama RTX 4060) y Mitigaciones Operativas"
description: "Diagnóstico empírico del timeout inicial (>25–30 s) en qwen3:8b-agent/qwen3:8b-8k por carga fría en VRAM de la RTX 4060 (8 GB), comparativa frío vs caliente (83–285 ms) y mitigaciones prácticas."
tags: [ollama, vram, rtx-4060, cold-start, timeout, observability, bdd, troubleshooting]
created: 2026-12-20
updated: 2026-12-20
status: active
---

# Latencia por Carga Fría en VRAM (Ollama RTX 4060)

Registro operativo del comportamiento observado el `2026-12-20` durante la suite **BDD/E2E** sobre `ollama-agent` (`127.0.0.1:8765`) → `Ollama` (`127.0.0.1:11434`).

> **Conclusión clave:** Un timeout inicial `> 25–30 s` en `qwen3:8b-agent` / `qwen3:8b-8k` **no indica un fallo de configuración** ni de red; corresponde a la **carga fría del modelo en VRAM** cuando Ollama lo descarga por inactividad (`expires_at`).

---

## 1. Evidencia empírica medida (`2026-12-20`)

| Prueba | Estado VRAM | Latencia | Resultado |
| :--- | :--- | ---: | :--- |
| `ollama-agent` → `qwen3:8b-agent` (`BDD-6`, `BDD-7`) | Frío (no cargado) | `30,017 ms` | Timeout (`OLLAMA_TIMEOUT.read = 30.0 s`) |
| Directo `127.0.0.1:11434/api/chat` (`think: false`) | Frío (no cargado) | `> 25,000 ms` | Timeout del cliente |
| Directo `127.0.0.1:11434/api/chat` (`think: false`) | **Caliente** (`6.18 GB` VRAM) | **`285 ms`** | `HTTP 200`, `reply='OK'` |
| `ollama-agent` → Privacy Gatekeeper (`BDD-6`) | **Caliente** | **`398 ms`** | `HTTP 200`, `provider=ollama`, `model=qwen3:8b-agent` |
| `ollama-agent` → Ollama local (`BDD-7`) | **Caliente** | **`91 ms`** | `HTTP 200`, `model=qwen3:8b-8k`, `reply='OK'` |
| `ollama-agent` → LiteLLM (`BDD-8`, `nemotron-lightning-nvidia`) | Frío / Caliente | `9,238 ms` / **`1,212 ms`** | `HTTP 200`, `done=True`, `reply='OK'` |

### Estado de GPU verificado (`nvidia-smi` + `GET /api/ps`)
- **GPU:** `NVIDIA GeForce RTX 4060 Laptop GPU` (`8,188 MiB` VRAM total)
- **Uso con modelo cargado:** `6,017 MiB` en `nvidia-smi` (`6,186,378,198` bytes en `/api/ps`)
- **Modelo residente:** `qwen3:8b-8k` (`context_length: 8192`)

---

## 2. Por qué ocurre frecuentemente

1. Ollama mantiene los modelos en VRAM durante un tiempo limitado por defecto (`keep_alive` ≈ `5 m`, visible en `expires_at` de `GET /api/ps`).
2. `qwen3:8b-8k` ocupa ~`6.18 GB` de los `8 GB` disponibles en la RTX 4060, por lo que cualquier recarga desde disco tras un periodo de inactividad requiere varios segundos o supera los `30 s` bajo carga de Windows/WSL.
3. `ollama-agent` actualmente define `OLLAMA_TIMEOUT.read = 30.0 s` en `ollama-agent/app/providers.py`, suficiente en caliente (`91–398 ms`) pero justo en el primer arranque frío.

---

## 3. Diagnóstico rápido antes de asumir un error

En PowerShell (Windows):

```powershell
# Ver si el modelo está cargado en VRAM y cuándo expira
(Invoke-RestMethod -Uri "http://127.0.0.1:11434/api/ps" -TimeoutSec 5).models |
  Select-Object name, size_vram, context_length, expires_at

# Verificar memoria libre en RTX 4060
nvidia-smi --query-gpu=name,memory.used,memory.total,utilization.gpu --format=csv
```

*(Nota: en PowerShell, si el binario `ollama` no está en `PATH`, usar siempre la API HTTP `127.0.0.1:11434/api/ps` y `/api/tags`).*

---

## 4. Mitigaciones recomendadas (de menor a mayor impacto)

1. **Reintento / warmup esperado en pruebas:** al ejecutar suites BDD/E2E o la primera consulta tras `>5 min` de inactividad, hacer un ping previo (`"Responde solo OK"`, timeout `60 s`) antes de medir latencia.
2. **Aumentar `OLLAMA_TIMEOUT.read` en frío (opcional):** elevar de `30 s` a `60 s` en `ollama-agent/app/providers.py` solo si el usuario desea absorber el arranque frío sin fallo en la primera llamada.
3. **Configurar `OLLAMA_KEEP_ALIVE` en Windows (opcional):** definir p. ej. `30m` para sesiones de trabajo continuas si no se requiere liberar VRAM para otra aplicación GPU.

---

## 5. Referencias relacionadas

- [ollama-agent-litellm-cbm-bridge.md](../systems/ollama-agent-litellm-cbm-bridge.md) — Backend `ollama-agent`, modo `litellm:<alias>` y bridge `/api/cbm/*`.
- [local-services-control-panel.md](../systems/local-services-control-panel.md) — Control allowlisted de servicios WSL2.
- [execution-timeouts-and-anti-hang-patterns.md](execution-timeouts-and-anti-hang-patterns.md) — Política estricta de timeouts anti-bloqueo.
- [runbook-operacion-remota-p0-p2-nextjs-ia.md](../raw/runbook-operacion-remota-p0-p2-nextjs-ia.md) — Runbook P0–P2.


================================================================================
# FILE: wiki/concepts/dsh-litellm-troubleshooting-and-quirks.md
================================================================================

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


================================================================================
# FILE: wiki/concepts/dsh-remote-connection-and-security.md
================================================================================

---
type: concept
title: "Conexión Remota, Pairing y Seguridad en DeepSeek Harness Web"
description: "Diagnóstico de la advertencia de dirección loopback en dsh web (127.0.0.1:3080), rechazo de wildcards (--host) y opciones seguras de acceso multi-dispositivo con Tailscale."
tags: [deepseek-harness, dsh, remote-access, security, tailscale, wsl2, pairing, tls]
created: 2026-12-19
updated: 2026-12-19
status: active
---

# Conexión Remota, Pairing y Seguridad en DeepSeek Harness Web

Análisis del mensaje de advertencia en **Settings → Remote connection** al iniciar `dsh --profile web-0.3-test` en WSL2, basado en la captura de UI verificada el 2026-12-19 y los flags reales de `@deepseek-ai/dsh@0.3.0-rc.4`.

> Relacionado:
> - Sistema principal: [deepseek-harness-dsh.md](../systems/deepseek-harness-dsh.md)
> - Publicación privada con Tailscale Serve: [remote-mcp-over-tailscale.md](../systems/remote-mcp-over-tailscale.md)
> - Enrolamiento Tailscale y OpenSSH: [remote-admin-setup-scripts.md](../systems/remote-admin-setup-scripts.md)

---

## 1. Hallazgos observados al iniciar `dsh web`

Al ejecutar `dsh --profile web-0.3-test` en WSL2, la CLI reporta:

```text
dsh web: http://127.0.0.1:3080/?token=<REDACTED>
dsh web: opening the default browser; pass --no-open to disable
```

En la interfaz **Settings → Remote connection** (navegador Chrome en Windows):
- **Advertencia amarilla:** *"This address cannot be used to sign in from another device; configure a reachable address, such as a LAN address or an already configured public or VPN address."*
- **Access address:** `http://127.0.0.1:3080/?token=<REDACTED>` (botón `Copy link`).
- **Pairing requests:** flujo de emparejamiento por comparación de códigos antes de aprobar otro dispositivo.
- **Device management:** `Chrome on Windows • Online • This device`.

> **Higiene de secretos:** tanto la salida de consola como la captura muestran un token de acceso en el query string (`?token=...`). Nunca debe almacenarse sin redactar en la wiki, commits, issues ni capturas públicas.

---

## 2. Por qué funciona en Windows Chrome pero no en otros dispositivos

1. **Loopback aislado (`127.0.0.1`):** el servidor web de `dsh` escucha por defecto exclusivamente en la interfaz loopback local.
2. **Reenvío WSL2 → Windows host:** Windows Chrome alcanza `http://127.0.0.1:3080` gracias al forwarding de localhost entre WSL2 y el host Windows (`Chrome on Windows • Online • This device`), por lo que la sesión local opera sin configuración adicional.
3. **Bloqueo intencional de wildcards:** según `dsh --profile web-0.3-test --help`, el parámetro `--host` **rechaza direcciones comodín** (`0.0.0.0` o `::`). Exige una única literal IPv4 o IPv6 concreta de una interfaz local para evitar exposición accidental en todas las redes.
4. **Inalcanzable para LAN/móvil:** cualquier otro equipo (Android, laptop secundaria o servidor AlmaLinux) interpreta `127.0.0.1` como su propia máquina, no como la estación WSL2.

---

## 3. Flags relevantes de red y confianza en `dsh web`

| Flag | Comportamiento verificado (`0.3.0-rc.4`) |
| :--- | :--- |
| `--host <host>` | Dirección de bind concreta IPv4/IPv6 de una interfaz local (rechaza wildcards) |
| `--port <port>` | Puerto de escucha (default `3080`; `0` elige puerto libre) |
| `--no-open` | No abre el navegador por defecto |
| `--public-url <url>` | Anuncia la raíz HTTP(S) pública/VPN en salida, `runtime-context` y `DSH_WEB_URL`; **no otorga confianza por sí sola** |
| `--trusted-host <authority...>` | Autoridades extra (`host` o `host:port`, repetible) aceptadas por el filtro de confianza `/api` |
| `--tls-cert <file>` / `--tls-key <file>` | Habilita HTTPS nativo con certificado PEM y llave privada sin cifrar |

---

## 4. Matriz de opciones según escenario

| Opción | Configuración | Seguridad | Cuándo usarla |
| :--- | :--- | :--- | :--- |
| **A. Solo local (actual)** | `dsh --profile web-0.3-test` (`127.0.0.1:3080`) | Muy alta (mínima superficie) | Desarrollo diario desde Windows Chrome |
| **B. VPN privada Tailscale (recomendada para móvil/remoto)** | `dsh --profile web-0.3-test --host <TAILSCALE_IP> --no-open` (o con `--tls-cert`/`--tls-key`) | Alta (tráfico cifrado WireGuard dentro del tailnet) | Acceso ocasional desde Android o equipo remoto ya enrolado |
| **C. Tailscale Serve / Reverse proxy HTTPS** | Mantener bind loopback + `--public-url https://<HOST>.ts.net --trusted-host <HOST>.ts.net --no-open` | Alta (TLS automático + control de autoridad en `/api`) | Acceso multi-dispositivo persistente sin exponer puertos LAN |
| **D. IP LAN directa** | `--host <IP_LAN>` (HTTP plano) | Baja/media (token viaja sin TLS en red local) | **No recomendada** salvo pruebas breves en red aislada |

---

## 5. Checklist de seguridad al habilitar acceso remoto

1. Preferir **Opción A** mientras no exista necesidad real de operar `dsh` desde Android u otro host.
2. Si se habilita acceso remoto, usar **Tailscale** (ya desplegado en el ecosistema Xeon-Nexus-Sentinel) y **nunca** abrir el puerto `3080` hacia Internet público en el router.
3. No confundir `--public-url` con autenticación: siempre combinar proxy HTTPS con `--trusted-host <authority>` explícito.
4. Revisar periódicamente **Settings → Remote connection → Device management** y aprobar **Pairing requests** solo tras comparar el código entre ambos dispositivos.
5. Mantener `dsh` en versión `0.3.0-rc.4` bajo perfil de prueba hasta validar que los cambios de red y plugins (`dsh-orchestrator`) sean estables.


================================================================================
# FILE: wiki/concepts/execution-timeouts-and-anti-hang-patterns.md
================================================================================

---
title: "Patrones Anti-Bloqueo y Políticas Estrictas de Timeout en Comandos del Agente"
type: "concept"
category: "resilience"
tags: ["timeout", "anti-hang", "networking", "agent-behavior", "best-practices", "devops"]
last_updated: "2026-11-22"
status: "active"
---

# Patrones Anti-Bloqueo y Políticas Estrictas de Timeout en Comandos del Agente

## 1. Análisis de Causa Raíz (Post-Mortem: Bloqueo de 39 Minutos)

Durante la preparación del entorno PXE a las 19:24 UTC, el agente emitió un comando de verificación HTTP contra el repositorio de arranque de AlmaLinux 9:
```bash
curl -I https://repo.almalinux.org/almalinux/9/os/x86_64/os/images/pxeboot/
```

### Factores Determinantes del Bloqueo:
1. **Ausencia de Parámetros de Timeout:** `curl` por defecto en Windows PowerShell no impone un límite de tiempo estricto para resolución de DNS o establecimiento de socket (`--connect-timeout` ni `--max-time`). Ante una latencia en el handshake o filtrado en el endpoint, el proceso quedó colgado indefinidamente.
2. **Delegación a Segundo Plano de Tarea Ligera:** El comando fue enviado con `WaitMsBeforeAsync: 5000` y al superar los 5 segundos pasó a tarea de segundo plano (`task-914`).
3. **Espera Reactiva Pasiva sin Guardia:** El agente finalizó el turno esperando el mensaje de notificación del sistema. Al no terminar el proceso hijo, el hilo de interacción quedó congelado por 39 minutos hasta la intervención manual del usuario.

---

## 2. Directivas Técnicas Obligatorias (Regla Anti-Hang)

Para garantizar que este comportamiento jamás se repita, se establecen las siguientes directivas de ingeniería:

### Regla 1: Timeouts Mandatorios y Acotados
Todo comando de red, consulta HTTP, sondeo de sockets o escaneo de puertos DEBE llevar parámetros de límite de tiempo explícitos:
- **En `curl`:** Siempre incluir `--connect-timeout 5 --max-time 10`.
- **En PowerShell `Invoke-WebRequest`:** Siempre pasar `-TimeoutSec 5`.
- **En sockets .NET / Python:** Configurar `ReceiveTimeout = 3000` y `socket.settimeout(3.0)`.

```powershell
# FORMA CORRECTA
curl -I --connect-timeout 5 --max-time 10 https://repo.almalinux.org/...
Invoke-WebRequest -Uri "https://..." -TimeoutSec 5 -UseBasicParsing
```

### Regla 2: Prohibición de Segundo Plano en Tareas de Diagnóstico
Los comandos de prueba de conectividad, verificación de URLs, comprobaciones de estado y sondeos de adaptadores son operaciones que **deben resolverse sincrónicamente en menos de 5 a 8 segundos**.
- Si un comando de diagnóstico no responde en 5 segundos, debe ser cancelado inmediatamente y el agente debe reportar el resultado (endpoint inalcanzable o timeout) sin ceder el control a una espera pasiva.

### Regla 3: Tareas de Fondo Exclusivas para Cargas Pesadas
Solo las transferencias de datos masivas (como respaldos de gigabytes con `rclone` o compilaciones de software extensas) tienen permitido ejecutarse en segundo plano, e incluso estas deben incluir telemetría periódica (`--stats 10s`) y un informe inmediato al usuario sin bloquear la conversación.


================================================================================
# FILE: wiki/concepts/vixl-agent-no-response-troubleshooting.md
================================================================================

---
type: concept
title: "Diagnóstico de turnos agénticos sin respuesta en Vixl"
description: "Distingue respuestas incompletas, fallos de tool calling, errores de proveedor y problemas del sandbox en Vixl con LiteLLM."
tags: [vixl, litellm, tool-calling, ollama, groq, troubleshooting, observability]
created: 2026-11-28
updated: 2026-11-28
---

# Diagnóstico de turnos agénticos sin respuesta en Vixl

## Resumen

Un turno puede terminar normalmente y aun así no mostrar una respuesta ni ejecutar una herramienta. La evidencia recopilada aquí muestra ese síntoma tanto con Groq GPT-OSS como con Qwen local: Vixl registró tokens de texto, pero su historial persistió solo una parte de razonamiento, sin texto final ni evento `tool-run`. Esta evidencia orienta la investigación hacia el manejo de respuestas/streams entre el proveedor, LiteLLM y Vixl, pero no identifica por sí sola cuál capa descartó el contenido.

El diagnóstico detallado y la configuración del stack están en [Vixl, LiteLLM, Ollama y MCP](../systems/local-autonomous-agent-stack-vixl-litellm.md).

## Evidencia reproducida

En dos chats nuevos de Vixl Agent se usó el mismo prompt de auditoría de PowerShell (741 caracteres):

| Proveedor seleccionado | Resultado guardado por Vixl | Uso de la llamada principal |
| --- | --- | --- |
| `groq-gpt-oss-120b` | Turno normal, solo parte `reasoning`; sin texto final ni `tool-run` | 5,680 tokens de entrada; 532 de salida (374 de razonamiento y 158 de texto) |
| `qwen3-agent-no-think` | Turno normal, solo parte `reasoning`; sin texto final ni `tool-run` | 5,680 tokens de entrada; 804 de salida (636 de razonamiento y 168 de texto) |

El fingerprint de ese prompt coincide también con un turno anterior de auditoría que sí produjo eventos `tool-run`. La herramienta de terminal y el prompt han funcionado, pero la ejecución no es consistente. Los conteos de `text_tokens` no demuestran que Vixl recibiera o persistiera ese texto: para distinguir proveedor de adaptador se necesita el `finish_reason`, el número de `tool_calls` y cualquier error/correlation ID del mismo turno.

Comprobaciones del intento Qwen:

- LiteLLM estaba escuchando en el puerto 4000 y `/health/liveliness` respondió HTTP 200.
- `/v1/models` devolvió HTTP 401 cuando se consultó sin autenticación; esa respuesta aislada no demuestra una caída.
- Ollama 0.40.18 respondió y mostraba `qwen3:8b-agent` cargado con contexto 16,384.
- No se encontró un archivo de log de LiteLLM en las ubicaciones consultadas. La sesión desatendida no permitió inspeccionar el buffer visual de su terminal.

## No confundir estos casos

| Señal | Interpretación |
| --- | --- |
| HTTP 429 con `TPM` excedido | Rechazo de cuota. El fallback puede ejecutarse si LiteLLM lo tiene configurado y la excepción coincide con su regla. |
| Finalización normal, sin texto ni `tool_calls` en la respuesta del proveedor | La respuesta del modelo/proveedor no pidió una herramienta o no produjo texto utilizable. |
| Respuesta del proveedor con `tool_calls`, pero Vixl sin `tool-run` | Investigar parsing, streaming y orquestación de herramientas de Vixl. |
| `tool-run` con `SANDBOX_UNAVAILABLE` | Fallo de sandbox/permiso de ejecución; distinto de una respuesta sin llamada a herramienta. |
| `MCP 4/4` | Confirma conexión de los servidores MCP mostrados, no la ejecución del terminal de Windows. |
| `think: false` en el alias Qwen | Control del modo thinking de Ollama; no aplica a Groq y no garantiza que el mensaje agéntico carezca de metadatos de razonamiento. |

El fallback Groq→Qwen solo responde a una llamada primaria fallida. No corrige una respuesta HTTP exitosa que termina sin una acción utilizable. Cambiar de Groq a Qwen es una prueba comparativa, no una solución confirmada para este síntoma.

## Secuencia de diagnóstico segura

1. En la terminal de LiteLLM, localizar la solicitud correspondiente y recoger solo el `finish_reason`, presencia/cantidad de `tool_calls`, código de error y correlation ID.
2. Correlacionar esos datos con el turno de Vixl:
   - Si la respuesta de LiteLLM contiene `tool_calls` y no existe `tool-run`, revisar el adaptador y el ciclo agéntico de Vixl.
   - Si no contiene ni `tool_calls` ni texto final, revisar el request/modelo seleccionado y su respuesta antes de modificar el fallback.
   - Si aparece un error de proveedor, tratarlo por su código; no clasificar una finalización normal como un 429.
   - Si existe `tool-run` con error de sandbox, resolver permisos/sandbox de forma separada.
3. Reproducir con una operación inocua y de solo lectura, con el sandbox habilitado y una sola herramienta explícita.
4. No habilitar logging bruto de prompts/respuestas ni guardar claves. Los mensajes de razonamiento no son necesarios para este diagnóstico.
5. No cambiar configuración de proveedor hasta determinar en qué límite desaparece la respuesta.

**Estado:** causa raíz pendiente de observar la respuesta de LiteLLM en la terminal durante un turno afectado. El proxy y Ollama estaban disponibles en la última comprobación.


================================================================================
# FILE: wiki/concepts/server-memory-and-bios-governance.md
================================================================================

---
type: concept
title: "Gobernanza de Memoria RAM, Arquitectura RDIMM/UDIMM y Configuración de Arranque en HP ProLiant ML150 G6"
description: "Estándares de memoria DDR3 ECC, incompatibilidad entre RDIMM y UDIMM, configuración de BIOS AMI v02.61 y arranque con Smart Array P410"
tags: [rdimm, udimm, ecc, hp-proliant, smart-array, bios, matrox-g200, memory-rules]
created: 2026-11-26
updated: 2026-11-26
---

# Gobernanza de Memoria RAM, Arquitectura RDIMM/UDIMM y Configuración de Arranque en HP ProLiant ML150 G6

Este documento compendia las reglas de arquitectura de hardware, directivas de población de memoria RAM DDR3 ECC y procedimientos de configuración de arranque (BIOS y Option ROM de controladora RAID) para el nodo servidor HP ProLiant ML150 G6 con procesadores Intel Xeon serie 5500 (Nehalem-EP).

---

## 1. Arquitectura de Memoria del Servidor (Intel Nehalem-EP / Xeon 5500)

El procesador Intel Xeon E5504 integra su propio controlador de memoria (IMC - Integrated Memory Controller) con arquitectura de **Triple Canal (Triple-Channel)** DDR3 a 800/1066/1333 MHz.

### Comparativa Tecnológica: RDIMM vs UDIMM

| Parámetro | RDIMM (Registered DIMM / terminación "R") | UDIMM (Unbuffered DIMM / terminación "E") |
| :--- | :--- | :--- |
| **Identificador Estándar** | `PC3-10600R`, `PC3-8500R` | `PC3-10600E`, `PC3-8500E` |
| **Componente Clave** | Chip de registro de hardware (RCD - Registering Clock Driver) que amortigua señales de comando y dirección. | Conexión eléctrica directa entre las líneas del bus del IMC y cada chip DRAM. |
| **Carga Eléctrica en CPU** | Muy baja; el procesador solo maneja la carga del registro, no de los chips individuales. | Elevada; la capacitancia y carga eléctrica se multiplican por cada chip DRAM insertado. |
| **Capacidad Máxima (ML150 G6)** | Hasta **48 GB** (Xeon 5500) o hasta **96 GB / 192 GB** (Xeon 5600) poblando los 12 zócalos. | Limitada a un máximo de **24 GB** en todo el servidor (máximo 2 zócalos por canal). |
| **Estabilidad y Tolerancia 24/7** | Misión crítica empresarial, reduce jitter y ruido eléctrico en el bus. | Estaciones de trabajo de entrada o microservidores de bajo consumo. |
| **Paradoja de Precios de Mercado** | **Extremadamente económicas** en reventa (surplus de datacenters; no sirven en PCs comunes). | **Más costosas** (alta demanda por usuarios que reviven placas de escritorio y estaciones Z). |

---

## 2. Incompatibilidad Absoluta y Regla de Coexistencia de Memoria

> [!CAUTION]
> **REGLA ABSOLUTA DE HARDWARE (HP QuickSpecs & Intel Memory Reference Code):**
> **ESTÁ TERMINANTEMENTE PROHIBIDO MEZCLAR MÓDULOS RDIMM CON UDIMM EN EL MISMO SISTEMA.**
>
> 1. **Incompatibilidad a Nivel de Placa y Sistema:** La prohibición aplica no solo al mismo canal, sino a **toda la placa base**.
> 2. **Comportamiento en Dual Socket:** Si se instala un segundo procesador Xeon (CPU2), **NO es posible** colocar RDIMM en el CPU1 y UDIMM en el CPU2. El bus QPI (QuickPath Interconnect) y la inicialización de la BIOS exigen un único modo de temporización y búfer homogéneo.
> 3. **Consecuencia de la Mezcla:** El código MRC (Memory Reference Code) de la BIOS se detiene en POST Fase 1, emite pitidos de error de memoria y bloquea la salida de vídeo (pantalla negra permanente).

---

## 3. Inventario de Módulos del Nodo y Diagnóstico de Adquisición

### A. Módulos Adquiridos (Tecnología Correcta)
* **Modelo:** Micron 4 GB `PC3-10600R` (`MT36JBZS51272PY-1G4D1`).
* **Especificación:** DDR3-1333 Registered ECC con paridad, diseño de bajo perfil.
* **Cantidad:** 2 módulos (8 GB totales).
* **Veredicto:** Son las memorias óptimas de grado servidor. Estandarizan el equipo en arquitectura RDIMM.

### B. Módulos Preexistentes (Heredados del Propietario Anterior)
* **Módulos Azules:** 2 × Nanya 4 GB 2Rx8 `PC3-10600E-9-10-E0` (HP P/N: `500210-071` / Kit `500672-B21`).
* **Módulo Verde:** 1 × Samsung 2 GB 2Rx8 `PC3-10600E-09-10-E1` (HP Spare: `501533-001` / Kit `500670-B21`).
* **Tipo:** UDIMM Unbuffered ECC.
* **Veredicto:** Piezas originales HP de catálogo que funcionaban solas sumando 10 GB, pero incompatibles con cualquier ampliación RDIMM.

### C. Directiva de Expansión Futura
Para ampliar la memoria del servidor a 16 GB, 24 GB o 48 GB:
* Adquirir exclusivamente módulos **RDIMM** (`PC3-10600R` o `PC3-8500R`) de 4 GB u 8 GB (ej. Micron, Samsung o Hynix de servidor).
* Descartar cualquier compra de módulos terminados en "E" (`10600E`).

---

## 4. Parámetros de BIOS AMI v02.61 para Arranque Fiable

Para evitar falsos bloqueos o fallos de arranque con la controladora **HP Smart Array P410** y discos SAS de 15,000 RPM:

| Parámetro en BIOS Setup | Valor Recomendado | Justificación Operativa |
| :--- | :--- | :--- |
| **`Quick Boot`** | **`[Disabled]`** | **Crítico:** Evita que la BIOS salte al bootloader antes de que la controladora Smart Array P410 termine de acelerar (spin-up) los discos SAS y registrar el volumen lógico. |
| **`Quiet Boot`** | **`[Disabled]`** | Elimina el logo gráfico estático de HP y muestra en consola cruda todos los mensajes del POST, códigos de error y saltos de GRUB. |
| **`1st Boot Device`** | **`[Hard Drive]`** | Destina el arranque al subsistema de almacenamiento principal. |
| **`2nd Boot Device`** | **`[Disabled]`** | Previene re-arranques accidentales hacia Windows o interfaces de red cuando se desea operar localmente. |
| **Submenú `Hard Disk Drives`** | **`1st Drive: [RAID:Smart Array P]`** | Designa la Option ROM de la controladora P410 como disco duro primario (BBS Priority). |

---

## 5. Configuración de Boot Volume en Option ROM de Smart Array P410

Si la BIOS no encuentra el sector de arranque de AlmaLinux 9 en `/dev/sda`:
1. Durante el POST, observar la inicialización de la controladora:
   ```text
   HP Smart Array P410 Controller (256MB, vX.XX)
   1 Logical Drive
   Press <F8> to configure
   ```
2. Pulsar **`F8`** para ingresar a la utilidad ACU (Array Configuration Utility) embebida en ROM.
3. Ingresar a **`Select Boot Volume`**.
4. Marcar explícitamente el **`Logical Drive 1`** (419 GB SAS RAID) como disco de arranque primario.
5. Guardar con **`F8`** y reiniciar.

---

## 6. Diagnóstico de Pantalla "Sin Señal" (Matrox G200e + Conversor VGA-HDMI)

La aparición recurrente del mensaje *"Sin señal"* en el monitor o televisor HDMI responde a dos factores físicos:
1. **Pausa por Detección de Cambio de RAM:** Tras retirar módulos y variar la capacidad (de 10 GB a 8 GB), la BIOS detiene el arranque con el mensaje `Memory size has changed. Press F1 to continue`. Si el monitor aún no sincroniza, la máquina parece apagada pero está esperando la tecla `F1`.
2. **Desincronización de Reloj en el Conversor VGA-HDMI:** El chip gráfico integrado **Matrox G200e** altera su frecuencia analógica al pasar del modo texto BIOS (720×400 @ 70Hz) al framebuffer del kernel Linux (`mgag200`). Los convertidores pasivos o activos de bajo costo pierden el enganche de fase y el monitor se apaga.
   * **Mitigación:** Esperar 60-90 segundos a que concluya el arranque del sistema operativo y acceder remotamente por red (SSH / Cockpit) o reconectar el cable de alimentación auxiliar USB del conversor.


================================================================================
# FILE: wiki/concepts/randomx-cache-isolation.md
================================================================================

---
type: concept
title: "Aislamiento de Recursos y Caché L3 en Minería RandomX"
description: "Fórmula de dimensionamiento de hilos para RandomX basada en 2 MB de caché L3 y gobernanza contra la inferencia de IA"
tags: [randomx, xmrig, cache-l3, numa, mineria, cpu, xeon]
created: 2026-11-22
updated: 2026-11-22
---

# Aislamiento de Recursos y Caché L3 en Minería RandomX

## 1. La Regla de Oro de RandomX (2 MB L3 por Hilo)

El algoritmo RandomX utilizado por Monero está diseñado para resistir ASICs mediante el uso intensivo de la memoria caché de nivel 3 (L3 Cache) y accesos de memoria aleatorios con alta sensibilidad a la latencia.

Cada hilo de minería en RandomX requiere estrictamente **2 MB de memoria caché L3**.

### Cálculo de Hilos Máximos

Para dimensionar los hilos de XMRig sin saturar el procesador:

`Hilos Máximos = Piso(Caché L3 Total en MB / 2)`

Por ejemplo:
- Intel Xeon E5520 (8 MB Caché L3): Hilos Máximos = 8 / 2 = 4 hilos.
- Intel Xeon X5670 (12 MB Caché L3): Hilos Máximos = 12 / 2 = 6 hilos.

Si se configuran más hilos de los permitidos por la caché física, los hilos excedentes deben acceder a la memoria RAM DDR3 para buscar los datos de Scratchpad, multiplicando la latencia por un factor de 10× y provocando una caída catastrófica del hashrate global.

## 2. Competencia de Memoria: IA vs Minería

Tanto la inferencia de modelos de lenguaje en CPU como la minería RandomX saturan por completo los canales de memoria del bus IMC. Ejecutar ambas tareas en paralelo degrada el rendimiento de la IA a menos de 1 token por segundo y reduce el hashrate en más del 70%.

### Algoritmo del Gobernador (`ai-miner-governor.sh`)

1. El script vigila la presencia de peticiones de inferencia activas en el puerto de Ollama / `llama.cpp`.
2. Al detectar inferencia en curso:
   - Envía comando HTTP `POST /1/pause` al minero XMRig.
   - Libera el 100% del ancho de banda del bus de memoria y núcleos para el modelo de IA.
3. Al concluir la generación del texto:
   - Envía comando HTTP `POST /1/resume` al minero.
   - Restablece la minería de fondo.


================================================================================
# FILE: wiki/concepts/remote-service-lifecycle-and-prompt-dispatch.md
================================================================================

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


================================================================================
# FILE: wiki/concepts/cpu-inference-tuning.md
================================================================================

---
type: concept
title: "Afinamiento de Inferencia de IA en CPU Xeon Legada"
description: "Estrategias de cuantización y compilación para inferencia de LLM en procesadores Intel Xeon sin soporte AVX2"
tags: [ia, llm, llama-cpp, cuantizacion, sse4-2, xeon, cpu]
created: 2026-11-22
updated: 2026-11-22
---

# Afinamiento de Inferencia de IA en CPU Xeon Legada

## 1. Desafío Arquitectónico: Ausencia de AVX2

Los procesadores Intel Xeon de la generación Nehalem y Westmere (LGA1366) carecen de los conjuntos de instrucciones vectoriales AVX y AVX2. Su límite vectorial se encuentra en **SSE4.2**. La mayoría de binarios precompilados modernos de PyTorch, TensorFlow o `llama.cpp` fallan con error de instrucción ilegal (`Illegal instruction (core dumped)`) si se ejecutan directamente.

## 2. Soluciones y Reglas de Optimización

1. **Compilación Nativa de `llama.cpp`:**
   - La herramienta debe compilarse desde el código fuente desactivando AVX y activando SSE4.2:
     `cmake -B build -DLLAMA_AVX=OFF -DLLAMA_AVX2=OFF -DLLAMA_FMA=OFF -DLLAMA_F16C=OFF`
2. **Selección de Modelos Cuantizados:**
   - Para CPUs con ancho de banda de memoria limitado (DDR3 ECC), los modelos óptimos son de 1B a 3B parámetros con cuantización agresiva `Q4_K_M` o `Q3_K_M`.
   - Ejemplos recomendados: Llama-3.2-1B-Instruct, Qwen2.5-0.5B / 1.5B, SmolLM2-1.7B.
3. **Mapeo en Memoria y Bloqueo de Paginación:**
   - Se debe utilizar la bandera `--mlock` para impedir que el sistema operativo mueva los pesos del modelo al espacio de intercambio (swap) en disco.
4. **Asignación de Hilos:**
   - El número de hilos de cómputo (`-t`) debe coincidir exactamente con el número de núcleos físicos del socket asignado (excluyendo Hyper-Threading para evitar contención de caché L1/L2).


================================================================================
# FILE: wiki/concepts/storage-optimization-and-gdrive-backup.md
================================================================================

---
title: "Optimización de Almacenamiento Local y Respaldo en Google Drive con Rclone"
type: "concept"
category: "storage"
tags: ["storage", "rclone", "gdrive", "backup", "windows11", "wsl", "disk-cleanup"]
last_updated: "2026-11-22"
status: "active"
---

# Optimización de Almacenamiento Local y Respaldo en Google Drive con Rclone

## 1. Visión General

El entorno de desarrollo y operación de **Xeon Nexus Sentinel** requiere balancear el espacio en disco de la estación de control (Laptop Windows 11 con WSL2) con las necesidades de compilación, modelos locales de IA y telemetría.

Para evitar saturación de la partición de sistema `C:`, se implementó una estrategia híbrida de dos niveles:
1. **Limpieza interna periódica sin privilegios de administrador:** Eliminación de cachés de npm, pip, NuGet, temporales de usuario y artefactos de desarrollo (`node_modules` inactivos, `.next/cache`).
2. **Respaldo y liberación de espacio en nube con `rclone`:** Conexión directa a Google Drive (cuenta de 5 TiB con 4.899 TiB disponibles) mediante binario portable en espacio de usuario (`C:\Users\lenin\rclone\rclone.exe`) y script de orquestación `scripts/gdrive-backup.ps1`.

---

## 2. Métricas de Capacidad Verificadas

- **Capacidad Total en Google Drive:** 5 TiB
- **Espacio Libre en Nube:** 4.899 TiB
- **Espacio Utilizado Actual:** 19.038 GiB
- **Espacio Recuperado en Windows C:** +19.91 GB (de 8.94 GB a 28.85 GB libres)
- **Espacio Reclamado en WSL2:** +33 GB (de 85 GB a 52 GB usados)

---

## 3. Automatización: `scripts/gdrive-backup.ps1`

El script implementa tres operaciones principales con validación de integridad previa al borrado:

| Acción | Modo Rclone | Comportamiento | Casos de Uso Recomendados |
| :--- | :--- | :--- | :--- |
| `Copy` | `rclone copy` | Duplica los archivos locales en la nube sin alterar el origen. | Respaldos preventivos de código, configuraciones y modelos. |
| `Move` | `rclone move` | Transfiere a la nube y **elimina localmente sólo tras verificación SHA-1**. | Liberación de espacio en carpetas de Descargas, renders o videos. |
| `Sync` | `rclone sync` | Mantiene el destino exactamente idéntico al origen. | Espejado unidireccional de directorios de trabajo. |

### Parámetros Principales
- `-SourcePath`: Ruta local de origen (ej: `C:\Users\lenin\Documents`).
- `-RemotePath`: Directorio remoto en Google Drive (ej: `gdrive:Backup/Documents`).
- `-BeforeDate`: Fecha de corte temporal (por defecto: `'2026-01-01'`).
- `-CheckLastAccess`: Validación dual estricta. Exige que el archivo no haya sido modificado ni abierto/leído (`LastAccessTime`) después de la fecha de corte. Protege archivos antiguos que se siguen utilizando activamente (como canciones o documentos de consulta frecuente).
- `-MinAgeDays`: Filtra únicamente archivos con más de N días de antigüedad (ej: `-MinAgeDays 60`).
- `-DryRun`: Switch de simulación que lista las acciones sin realizar ningún cambio ni borrado.

---

## 4. Regla de Inactividad Real (LastWriteTime vs LastAccessTime)

En Windows 11 NTFS, la actualización de último acceso se encuentra habilitada (`DisableLastAccess = 2`). Una auditoría sobre 170,495 archivos reveló que 40,842 archivos modificados antes de 2026 (23.77 GB) fueron abiertos y utilizados durante 2026.
Para evitar archivar o borrar archivos de consulta activa (como la música o referencias cotidianas), el sistema requiere la evaluación conjunta:
`LastWriteTime < FechaCorte Y LastAccessTime < FechaCorte`.

---

## 4. Ejemplos de Uso en PowerShell

### Simulación preventiva (Dry-Run)
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\gdrive-backup.ps1 -SourcePath "C:\Users\lenin\Downloads" -MinAgeDays 60 -Action Move -DryRun
```

### Liberación real de espacio para archivos con más de 60 días
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\gdrive-backup.ps1 -SourcePath "C:\Users\lenin\Downloads" -MinAgeDays 60 -Action Move
```

### Respaldo de proyectos o documentos sin borrar localmente
```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\scripts\gdrive-backup.ps1 -SourcePath "C:\Users\lenin\Documents" -Action Copy
```


================================================================================
# FILE: wiki/concepts/headless-boot-diagnostics-and-telemetry.md
================================================================================

---
type: concept
title: "Diagnóstico de Arranque Headless, Telemetría de Capa de Enlace y Automatización de iPXE"
description: "Patrones de diagnóstico sin monitor para servidores legados con fallas de sincronismo de vídeo, telemetría por velocidad de enlace PHY (100M/1G) y arranque asistido por iPXE"
tags: [headless, pxe, ipxe, telemetry, matrox-g200, diagnostics, sanboot, cr2032, bios]
created: 2026-11-26
updated: 2026-11-26
---

# Diagnóstico de Arranque Headless, Telemetría de Capa de Enlace y Automatización de iPXE

Este documento compendia las técnicas avanzadas de telemetría de red, monitoreo de estados de hardware sin monitor y automatización de arranque diseñadas para operar con el nodo servidor **HP ProLiant ML150 G6** cuando la salida de vídeo analógica (Matrox G200e + conversor activo VGA-HDMI) es inestable o efímera.

---

## 1. El Desafío Físico: Cegueras Visuales en Hardware Legado

En servidores empresariales torre de generación G6/G7 (2009-2011), el monitoreo visual tradicional mediante monitores HDMI comerciales falla por tres razones físicas:
1. **Pérdida de Sincronismo del DAC Analógico:** El chip gráfico integrado **Matrox G200e** altera repetidamente sus frecuencias de refresco horizontal y vertical al conmutar entre el logotipo gráfico inicial (640×480 @ 60Hz), el modo texto del BIOS AMI (720×400 @ 70Hz), las Option ROMs de controladoras PCIe y el framebuffer del kernel Linux (`mgag200drmfb`).
2. **Desconexión del Conversor Activo VGA-HDMI:** Los conversores analógico-digitales comerciales pierden el enganche de fase (Phase-Locked Loop / PLL) ante transiciones de vídeo de menos de 500 ms, provocando que los televisores modernos (como LG) entren en modo de ahorro de energía (*"No signal / Power Saving Mode"*).
3. **Brevedad de Mensajes Críticos en Pantalla:** Avisos como `Press <ESC> to boot....1` duran exactamente un segundo antes de que la BIOS tome la decisión de arranque por defecto, haciendo humanamente imposible la verificación o captura visual interactiva.

---

## 2. Telemetría de Capa de Enlace (L2/PHY) como Monitor de Estado

Ante la ausencia de vídeo, el estado del hardware del servidor se infiere con precisión milimétrica analizando la velocidad de enlace (*LinkSpeed*) y el tráfico de tramas en la tarjeta de red Gigabit integrada (HP NC107i / Broadcom BCM5723):

```text
[Servidor Apagado / Standby]  ---> Link: Desconectado o 10 Mbps (solo BMC/iLO si está energizado)
[POST de BIOS / Setup F10]    ---> Link: 100 Mbps (Broadcom PHY en modo ahorro/compatibilidad BIOS)
[Option ROM Broadcom MBA]     ---> Link: 100 Mbps o 1 Gbps (Peticiones DHCP DISCOVER en puerto UDP 67)
[Kernel Linux / Driver tg3]   ---> Link: 1 Gbps (Negociación Full Duplex Gigabit 1000 Mbps)
```

### Regla Diagnóstica de Transición de Velocidad:
* **Si el enlace salta de 100 Mbps a 1 Gbps:** Significa inequívocamente que el hardware del servidor superó el POST y el kernel de Linux (o el firmware avanzado de red) tomó el control del bus PCI Express e inicializó el controlador `tg3`. La falta de imagen es 100% atribuible al conversor de vídeo.
* **Si el enlace permanece en 100 Mbps indefinidamente:** El servidor continúa en la fase de BIOS o se encuentra en pausa por advertencia interactiva (`Press <F1> to continue` o `Press <ESC> to boot`).

---

## 3. Resiliencia Ante la Pérdida de NVRAM/CMOS (Batería CR2032)

Cuando la batería de litio CR2032 de la placa base se encuentra agotada (0.0 V):
1. **Microcaída de Tensión en Reinicio:** Durante un reinicio por software (*warm reset*), la línea de voltaje principal cae temporalmente para resetear el Southbridge (ICH10R). Sin la batería de 3V para sostener los registros CMOS, se genera un error de suma de verificación (*CMOS Checksum Bad*) y la placa carga los valores por defecto de fábrica de 2011.
2. **Estrategia de Mitigación por Red (Fallback de Fábrica):**
   * En los valores de fábrica, la BIOS del ML150 G6 busca unidades ópticas y luego ejecuta de forma obligatoria el arranque por red **PXE (`Network:MBA`)**.
   * Esto permite utilizar la laptop como un **orquestador maestro de rescate** que no depende de la memoria de la placa base.

---

## 4. Arquitectura de Arranque Automatizado con iPXE (`sanboot 0x80`)

Para garantizar que el servidor siempre cargue AlmaLinux 9 instalado en los discos duros SAS de la controladora Smart Array P410 sin importar la pérdida de configuración del BIOS, el script `boot.ipxe` en la laptop implementa un despachador inteligente:

```ipxe
#!ipxe
set menu-timeout 3000
set submenu-timeout ${menu-timeout}

:start
menu Xeon Nexus Sentinel - Menu de Inicio Automatizado
item --default --key s local_sas  [S] Arrancar AlmaLinux 9 desde Disco SAS Local (0x80)
item --key r rescue_boot          [R] Arrancar Modo Rescate de Linux por Red
item --key i reinstall            [I] Reinstalar AlmaLinux 9 (Kickstart Automatico)
choose --timeout ${menu-timeout} --default local_sas target && goto ${target}

:local_sas
echo Arrancando AlmaLinux 9 desde disco SAS local (0x80)...
sanboot --no-describe --drive 0x80 || goto fallback_exit

:fallback_exit
echo [AVISO] sanboot fallo o no respondio. Saliendo de iPXE...
exit 1
```

### Mecánica de Ejecución:
1. El servidor arranca por PXE y descarga `undionly.kpxe` vía TFTP.
2. iPXE ejecuta `boot.ipxe` por HTTP local (puerto 8000).
3. Tras una cuenta regresiva de 3 segundos, `sanboot --no-describe --drive 0x80` invoca directamente la interrupción BIOS INT 13h sobre el dispositivo `0x80` (el arreglo RAID 1 de 419 GB de la Smart Array P410).
4. El MBR de AlmaLinux 9 toma el control y carga el sistema operativo de forma desatendida.

---

## 5. Matriz de Scripts de Diagnóstico Robusto (Suite Headless)

Para diagnosticar sin depender de la salida de vídeo, se establecen cuatro monitores automáticos en la estación de control:

| Script | Propósito | Detección Clave |
| :--- | :--- | :--- |
| `monitor-link-speed.ps1` | Monitorea la velocidad de enlace físico (100M vs 1G). | Distingue entre estado BIOS (100M) y estado Linux Kernel (1G). |
| `sniff-dhcp-traffic.py` | Escucha pasiva de tramas DHCP DISCOVER/REQUEST en puerto 67 UDP. | Identifica si el servidor está en fase de arranque PXE ROM o de cliente OS. |
| `scan-active-ssh.py` | Barrido asíncrono con timeout corto (0.3 s) sobre subred `192.168.137.0/24`. | Detecta la apertura inmediata del puerto 22 SSH al terminar el boot. |
| `recover-vga-hdmi.bat` | Reseteo por software de alimentación de concentradores USB vinculados al conversor. | Fuerza el reenganche de fase analógica en pantallas externas. |

---

## 6. Firma de Eventos de Carga Masiva y Mitigación Vía B

Durante las pruebas de despliegue en vivo se identificó el patrón de telemetría característico de un desbordamiento de ramdisk en BIOS Legacy:

```text
[T+00s] Enlace Ethernet pasa a Up a 1 Gbps (Tarjeta Broadcom activa en PXE)
[T+05s] DHCP DISCOVER (BIOS PXE ROM) -> DHCPOFFER -> TFTP undionly.kpxe (80 KB)
[T+08s] iPXE Client solicita boot.ipxe por HTTP (200 OK)
[T+10s] Descarga masiva HTTP: vmlinuz (15 MB) e initrd.img (228 MB) a ~50 MB/s
[T+15s] Fin de transferencia de 243 MB (LED de red parpadea intensamente)
[T+45s] Silencio de red -> DHCP DISCOVER (BIOS PXE ROM) cíclico
```

### Diagnóstico Forense:
* La BIOS AMI de 2011 no logra mapear contiguamente un ramdisk de 228 MB al descomprimirse en memoria real (alcanza 700+ MB), colisionando con el área EBDA o buffers de la Smart Array P410 y disparando una excepción de CPU (*Triple Fault*).
* El parámetro deprecado `vga=normal` en kernels modernos de RHEL 9 (5.14+) acelera el pánico de kernel al intentar ejecutar llamadas de selector de vídeo de 16 bits inexistentes.

### Solución Vía B (Oficial AlmaLinux 9):
1. **Separación de Etapas:** Incorporación de `inst.stage2=http://repo.almalinux.org/almalinux/9/BaseOS/x86_64/os` en los parámetros de kernel en `boot.ipxe`, permitiendo a Dracut cargar el entorno de Anaconda bajo demanda por HTTP.
2. **Purga de Parámetros de Vídeo de 16 bits:** Eliminación estricta de `vga=normal` y fijación de `nomodeset inst.text console=tty0 console=ttyS0,115200n8`.
3. **Kickstart Permisivo:** Inclusión de `selinux --permissive` y sincronización con `chronyd` para desacoplar el arranque de la fecha de 2011 de la batería CMOS agotada.
## 5. Diagnóstico de la Secuencia de Pantalla AMI BIOS O21 y USB Mass Storage

Durante el ciclo de arranque del HP ProLiant ML150 G6 con firmware AMI BIOS O21 (18/01/2011), la última pantalla observable en modo texto muestra:
```text
BMC Fan Curve updating...Done
Auto-Detecting Third Master....ATAPI CDROM
Third Master : hp DVDROM DH40N IS01
               Ultra DMA Mode-5
Auto-detecting USB Mass Storage Devices ..
00 USB mass storage devices found and configured.
```

### Interpretación Forense del Hito:
1. **No es un cuelgue del sistema:** Este mensaje no indica un error ni bloqueo de memoria; es la culminación de la fase de sondeo de periféricos de almacenamiento USB en la BIOS.
2. **Transferencia de Control a Option ROM:** Inmediatamente después de este mensaje, la BIOS concluye el POST primario y cede el control a las Option ROMs secundarias:
   - ROM de la controladora HP Smart Array P410 (para arranque SAS).
   - ROM de red Broadcom MBA (para arranque PXE).
3. **Causa del Síntoma Sin Señal:** Durante el handoff entre la BIOS (modo texto VGA 720x400) y la inicialización de la controladora RAID / GRUB / Kernel (`nomodeset`), el chip gráfico Matrox G200 suspende brevemente el refresco horizontal y vertical. Convertidores activos VGA a HDMI de bajo costo pierden la sincronización HDMI, proyectando "Sin señal" en pantallas modernas aunque el servidor continúa arrancando de forma transparente.
4. **Verificación Definitiva:** El cambio del enlace físico de 100 Mbps a 1 Gbps y la respuesta del puerto SSH 22 confirman que el sistema operativo toma el control y se ejecuta en background sin depender del monitor.


================================================================================
# FILE: wiki/concepts/secrets-management-and-gitguardian.md
================================================================================

---
type: concept
title: "Gestión Segura de Credenciales y Validación con GitGuardian"
description: "Estrategias de protección de secretos, aislamiento de contraseñas en hosting estático y uso del nivel gratuito de GitGuardian"
tags: [seguridad, secretos, gitguardian, ggshield, devsecops, jwt]
created: 2026-11-22
updated: 2026-11-22
---

# Gestión Segura de Credenciales y Validación con GitGuardian

## 1. ¿Por Qué las Credenciales NO Quedan Expuestas en GitHub?

### A. Capa Frontend (GitHub Pages)
- El panel de control se compila a JavaScript estático (`output: 'export'`).
- El código en GitHub Pages **no almacena ni incluye la contraseña del administrador**.
- Cuando el usuario ingresa sus datos en `/login/`:
  1. El navegador utiliza la Web Crypto API (`crypto.subtle.digest`) para calcular el hash SHA-256 de la contraseña en la memoria volátil del navegador.
  2. El frontend despacha una petición `POST /api/auth/login` con el usuario y el hash al Cloud Relay.
  3. Ni la contraseña en claro ni las credenciales maestras quedan en el árbol de Git ni en los archivos HTML/JS estáticos.

### B. Capa de Servicios (Cloud Relay en Koyeb / Zeabur / Render)
- El microservicio en Python lee las credenciales exclusivamente desde **variables de entorno del sistema operativo del contenedor**:
  - `ADMIN_USER`
  - `ADMIN_PASSWORD_HASH`
  - `JWT_SECRET_KEY`
  - `SERVER_INGEST_TOKEN`
- Estas variables se definen directamente en la consola web del proveedor cloud (fuera del repositorio) y `.gitignore` bloquea cualquier archivo `.env` o token local.

---

## 2. Implementación Gratuita de GitGuardian

GitGuardian ofrece un plan gratuito permanente (Free Tier) para desarrolladores individuales y proyectos personales (hasta 25 desarrolladores):

### Opción A: GitGuardian GitHub App (Monitoreo en la Nube)
1. Instalar la aplicación gratuita **GitGuardian** desde el GitHub Marketplace:
   `https://github.com/marketplace/gitguardian`
2. Seleccionar el repositorio `merolhack/xeon-nexus-sentinel`.
3. Cada vez que se realiza un `git push` o un Pull Request, los servidores de GitGuardian escanean automáticamente todos los commits. Si se detecta un token o clave privada, el desarrollador recibe una notificación de incidente inmediata.

### Opción B: CLI `ggshield` Local (Shift-Left DevSecOps)
Permite bloquear la creación del commit en la propia máquina antes de que los datos salgan hacia internet:
1. Instalar `ggshield` en el entorno WSL o Windows:
   ```bash
   pip install ggshield
   ```
2. Iniciar sesión con la cuenta gratuita:
   ```bash
   ggshield auth login
   ```
3. Activar el hook pre-commit:
   ```bash
   ggshield install -m repo
   ```
   A partir de ese momento, `ggshield secret scan pre-commit` se ejecutará en cada `git commit`.

### Opción C: Escaneo Nativo Integrado en el Repositorio (`scripts/scan-secrets.sh`)
Para operar de inmediato sin depender de cuentas externas:
- El repositorio incluye [scripts/scan-secrets.sh](file:///wsl.localhost/ubuntu-20.04/home/merolhack/fl/xeon-nexus-sentinel/scripts/scan-secrets.sh) y [.githooks/pre-commit](file:///wsl.localhost/ubuntu-20.04/home/merolhack/fl/xeon-nexus-sentinel/.githooks/pre-commit).
- Verifica mediante expresiones regulares que ningún cambio preparado contenga tokens de GitHub (`ghp_`), AWS (`AKIA...`), claves privadas SSH/RSA (`BEGIN PRIVATE KEY`) o tokens JWT.
- Activar los hooks compartidos con:
  ```bash
  git config core.hooksPath .githooks
  ```


================================================================================
# FILE: wiki/concepts/hardware-upgrades-and-crypto-orchestration.md
================================================================================

---
type: concept
title: "Guía de Expansión de Hardware, Despliegue de LLMs SSE4.2 y Orquestación Cripto"
description: "Especificaciones de actualización a doble CPU Xeon, disipador HP, memorias RDIMM, viabilidad de GPU, compilación de llama.cpp para SSE4.2 y orquestación DePIN/Cripto en HP ProLiant ML150 G6"
tags: [hardware, xeon-upgrade, heatsink, rdimm, gpu-viability, sse42, llama-cpp, denet-storage, crypto-orchestrator, depin]
created: 2026-11-26
updated: 2026-11-26
---

# Guía de Expansión de Hardware, Despliegue de LLMs SSE4.2 y Orquestación Cripto

## 1. Política de Periféricos y Modo Headless
* **Acceso y Operación Primaria:** El servidor opera en modo *headless* 100% autónomo. La interfaz de gestión primaria es OpenSSH (`ssh root@192.168.137.50`) a través del enlace Gigabit de 1 Gbps.
* **Uso del Teclado Físico:** Conectar un teclado USB es posible para emergencias de consola local, pero **completamente innecesario en producción**.
* **Impacto en el Arranque (POST):** Durante la inicialización del firmware AMI BIOS O21 (2011), la rutina `Auto-detecting USB Mass Storage Devices` interroga los puertos USB. Conectar teclados u otros periféricos en el arranque puede causar demoras de sondeo o pausas interactivas si la BIOS intenta registrarlos como dispositivos de almacenamiento masivo. Se recomienda mantener los puertos USB libres durante los reinicios normales.

---

## 2. Hoja de Ruta de Expansión de Procesadores y Disipador (Doble Zócalo LGA 1366)

La placa base del HP ProLiant ML150 G6 (chipset Intel 5520/5500) cuenta con dos zócalos LGA 1366. El zócalo secundario (CPU 2) se encuentra actualmente desocupado bajo el protector plástico amarillo de fábrica (*CAUTION*).

### A. Opciones de Procesadores Compatibles
1. **Opción Económica (Paridad Absoluta):**
   * Añadir un segundo **Intel Xeon E5504** idéntico al actual (Nehalem-EP, 45 nm, 2.00 GHz, 4 núcleos / 4 hilos, 4 MB caché L3, TDP 80W).
   * Total: 8 núcleos físicos / 8 hilos, 8 MB caché L3 combinada.
2. **Upgrade de Alto Rendimiento Recomendado (Westmere-EP, 32 nm):**
   * Reemplazar por un par emparejado de **Intel Xeon X5670** (2.93 GHz, Turbo 3.33 GHz) o **Intel Xeon X5675** (3.06 GHz, Turbo 3.46 GHz).
   * Características por procesador: 6 núcleos físicos / 12 hilos, **12 MB de caché L3**, TDP de 95W.
   * Total del Servidor: **12 núcleos físicos / 24 hilos** y **24 MB de caché L3 total**.
   * Beneficio: Duplica el rendimiento computacional, habilita 12 hilos de inferencia/cómputo y amplía el límite direccionable de RAM hasta 96 GB / 192 GB.

### B. Disipador Térmico para el Segundo Zócalo (CPU 2)
* El segundo zócalo requiere el disipador pasivo diseñado específicamente para el chasis ML150 G6, que canaliza el flujo de aire de los ventiladores frontales:
  * **HP Spare Part Number:** `513944-001`.
  * **HP Option Kit:** `487109-B21`.
  * **Características Físicas:** Base de cobre con aletas de aluminio y 4 tornillos de resorte cautivos con rosca LGA 1366. No se deben utilizar disipadores estándar de escritorio (LGA 115x o LGA 1366 con anclaje de plástico *push-pin*) debido a la distancia de perforación y presión del socket de servidor.

---

## 3. Gobernanza y Compatibilidad de Memorias RAM para Expansión

El servidor cuenta actualmente con **8 GB (2x 4 GB)** limpios en DDR3 Registered ECC Micron (`MT36JBZS51272PY-1G4D1`, `PC3-10600R`).

### Reglas Estrictas de Adquisición:
1. **Tipo Obligatorio: DDR3 ECC Registered (RDIMM):**
   * Módulos con sufijo **`R`**: **`PC3-10600R`** (1333 MHz) o **`PC3-8500R`** (1066 MHz), o variantes de bajo voltaje **`PC3L-10600R`** (1.35V retrocompatibles a 1.5V).
   * Organización recomendada: **Dual Rank (`2Rx4` o `2Rx8`)**.
2. **Prohibición Absoluta:**
   * **PROHIBIDO:** Módulos Unbuffered ECC terminados en **`E`** (como `PC3-10600E` UDIMM) y módulos no-ECC de escritorio común.
   * **PROHIBIDO:** Memorias de reducción de carga (**LRDIMM**, sufijo `L`).
   * **PROHIBIDO:** Mezclar RDIMM y UDIMM en la misma placa base (el controlador MRC de Intel detendrá el arranque con fallo de memoria).
3. **Población en Triple Canal:**
   * Cada CPU gestiona 3 canales de memoria con 6 ranuras (3 blancas primarias `1A`, `2A`, `3A` y 3 negras secundarias `1B`, `2B`, `3B`).
   * Para conservar el ancho de banda óptimo de 3 canales, adquirir módulos en múltiplos de **3 o 6 por procesador**:
     * Con 1 CPU: 3x 4 GB (12 GB) o 6x 4 GB (24 GB) / 3x 8 GB (24 GB) o 6x 8 GB (48 GB).
     * Con 2 CPUs: 6x 4 GB (24 GB) o 12x 4 GB (48 GB) / 12x 8 GB (96 GB).

---

## 4. Viabilidad y Restricciones de Tarjetas Gráficas (GPU)

Es técnicamente viable incorporar una tarjeta gráfica para aceleración de inferencia o vídeo, sujeta a cuatro factores limitantes del chasis:

1. **Fuente de Poder Delta 460W:** Entrega un máximo combinado de 385W en el riel de +12V y **carece por completo de conectores auxiliares de alimentación PCIe (6 u 8 pines)**.
2. **Límite de Consumo del Bus PCIe:** La ranura PCIe 2.0 x16 entrega un máximo de **75W**. Toda GPU debe ser alimentada exclusivamente por la ranura.
3. **Espacio Físico y Deflector de Aire:** El deflector plástico azul (*air baffle*) limita la longitud y grosor de las tarjetas; se prefieren modelos de ranura simple (*single-slot*) o perfil bajo.
4. **Firmware BIOS Legacy:** La BIOS AMI de 2011 no cuenta con UEFI moderno, lo que puede provocar que GPUs recientes (RTX serie 4000 o AMD RX 6000/7000) no den vídeo ni permitan el POST.

### Tarjetas Recomendadas (75W sin conectores auxiliares):
* **Inferencia de IA Ligera / CUDA:**
  * **NVIDIA Quadro P2000 (5 GB GDDR5):** Formato *single-slot* ultra-delgado, 75W, arquitectura Pascal, 5 GB de VRAM para descargar capas de modelos en GPU.
  * **NVIDIA Quadro P1000 (4 GB GDDR5):** Formato bajo perfil, consumo de 47W, 4 GB de VRAM.
  * **NVIDIA GeForce GTX 1650 (4 GB GDDR5/GDDR6):** Versión estándar de 75W sin conector PCIe de 6 pines.
  * **NVIDIA GeForce GTX 1050 Ti (4 GB GDDR5):** 75W sin conector auxiliar.
* **Transcodificación y Salida Básica:**
  * **NVIDIA GeForce GT 1030 (2 GB GDDR5, 30W)** o **Quadro P620 / P400**.

---

## 5. Arquitectura de Despliegue de LLMs en CPU SSE4.2 (7.0 GiB Libres)

### Limitación Vectorial de la CPU
El procesador Intel Xeon E5504 cuenta con extensiones **SSE4.2**, pero **carece de instrucciones AVX y AVX2**. Por esta razón, los binarios precompilados genéricos (como la distribución binaria de Ollama o builds universales de llama.cpp) fallan inmediatamente con `Illegal instruction (core dumped)`.

### Compilación Especializada de `llama.cpp` en AlmaLinux 9:
```bash
# 1. Herramientas base y dependencias
dnf groupinstall -y "Development Tools"
dnf install -y cmake git python3-pip

# 2. Clonado en partición de datos (/home tiene 340 GB libres)
cd /home
git clone https://github.com/ggerganov/llama.cpp.git
cd llama.cpp

# 3. Compilación limpia para SSE4.2 sin instrucciones vectoriales no soportadas
cmake -B build -DLLAMA_AVX=OFF -DLLAMA_AVX2=OFF -DLLAMA_FMA=OFF -DLLAMA_F16C=OFF
cmake --build build --config Release -j4
```

### Modelos Óptimos con Cuantización Q4_K_M (Formato GGUF):
Con **7.0 GiB libres en RAM** en AlmaLinux 9, los siguientes modelos caben íntegramente en memoria sin recurrir a disco:
* **Llama-3.2-1B-Instruct** (~0.8 GB en Q4_K_M): Inferencia a ~18 tokens/s, ideal para clasificación y extracción de datos.
* **Qwen2.5-1.5B-Instruct** (~1.1 GB en Q4_K_M): Excelente dominio en español y asistencia general.
* **Llama-3.2-3B-Instruct** (~2.0 GB en Q4_K_M): Alta fidelidad conversacional y seguimiento de instrucciones.
* **Qwen2.5-3B-Instruct** (~2.1 GB en Q4_K_M): Razonamiento y estructuración de salidas JSON.

*Ejecución con bloqueo en memoria RAM (bloquea el paging a swap):*
```bash
./build/bin/llama-cli -m /home/modelos/Llama-3.2-3B-Instruct-Q4_K_M.gguf -p "Tu consulta aqui" -t 4 --mlock
```

---

## 6. Integración con DeNet Storage y Orquestación Cripto / DePIN

El servidor HP ProLiant ML150 G6 es una plataforma ideal para orquestar servicios de infraestructura descentralizada 24/7 sin recurrir a minería intensiva de CPU:

### A. DeNet Storage (Nodo Datakeeper)
* **Requisitos:** Servidor Linux con alta disponibilidad de red y almacenamiento en disco.
* **Asignación en el Servidor:** La partición `/home` dispone de **340 GB libres en XFS** respaldada por discos SAS de 15,000 RPM en arreglo RAID Smart Array P410.
* **Implementación:** Asignar entre 150 GB y 250 GB de almacenamiento dedicado para el nodo DeNet (vía contenedor Docker o binario nativo), generando recompensas por provisión de espacio sin consumir CPU ni agotar la RAM.

### B. Orquestador de Servicios y Nodos Cripto
1. **Nodos Ligeros y Servidores Proxy RPC:**
   * Servidor de balanceo y caché RPC local para redes EVM o servidor Electrum para Bitcoin.
   * Permite que aplicaciones locales o bots consulten el estado de la blockchain con latencias mínimas sin sobrecargar recursos.
2. **Bots de Automatización y Trading:**
   * Ejecución ininterrumpida de bots en Python o Node.js para monitoreo de liquidez en DEXs, arbitraje o alertas de transferencias en contratos inteligentes.
3. **Redes DePIN sin Colateral (Colocalización en Docker):**
   * **Grass Network:** Compartición de ancho de banda residual en contenedor aislado.
   * **Mysterium / Presearch:** Servicios de red descentralizados livianos.
4. **Centro de Telemetría y Monitoreo:**
   * Servidor de métricas central con Prometheus y Grafana para supervisar nodos externos, billeteras o granjas de cómputo, complementado con el daemon `xeon-sentinel` y Cockpit en el puerto 9090.


================================================================================
# FILE: wiki/concepts/static-client-auth.md
================================================================================

---
type: concept
title: "Autenticación Criptográfica para Clientes Estáticos"
description: "Esquema de autenticación sin backend dinámico en hosting estático mediante Web Crypto API y tokens JWT"
tags: [seguridad, web-crypto-api, jwt, static-auth, sha256]
created: 2026-11-22
updated: 2026-11-22
---

# Autenticación Criptográfica para Clientes Estáticos

## 1. El Reto del Hosting Estático en GitHub Pages

GitHub Pages distribuye contenido exclusivamente estático (HTML, CSS y JS compilados). No existe un servidor Node.js o PHP intermedio para gestionar sesiones con cookies seguras `HttpOnly` originadas en el mismo dominio.

## 2. Flujo de Autenticación Criptográfica

Para permitir la visualización privada de métricas:

1. **Ingreso en el Cliente:** El usuario introduce su nombre de usuario y contraseña en la página `/login/`.
2. **Pre-hashing con Web Crypto API:** El navegador calcula un hash SHA-256 de la contraseña utilizando la API nativa `crypto.subtle.digest`. Nunca se transmite la contraseña en texto plano en la red.
3. **Petición al Cloud Relay:** El frontend envía las credenciales hasheadas a la ruta `POST /api/auth/login` del microservicio FastAPI en la nube.
4. **Validación Segura:** La API compara el usuario y el hash con las variables de entorno `ADMIN_USER` y `ADMIN_PASSWORD_HASH` mediante comparación en tiempo constante (`hmac.compare_digest`) para prevenir ataques de temporización.
5. **Emisión de Token JWT:** Si la validación es correcta, la API emite un token JWT firmado con algoritmo HS256 y un tiempo de expiración (ej. 24 horas).
6. **Almacenamiento en `sessionStorage`:** El frontend guarda el token únicamente en la memoria de la pestaña del navegador (`sessionStorage`), reduciendo el riesgo de persistencia indebida.
7. **Guardia de Navegación (`AuthGuard`):** Las rutas protegidas validan la presencia y vigencia del token antes de renderizar los gráficos de telemetría.


================================================================================
# FILE: wiki/concepts/local-vlm-hallucinations-and-autonomous-harness-limits.md
================================================================================

# Límites de Modelos VLM Locales (8B) y Riesgos en Harnesses Autónomos sin Supervisión

---
title: Límites de Modelos VLM Locales (8B) y Riesgos en Harnesses Autónomos sin Supervisión
type: concept
tags: [local-ai, vlm, computer-vision, hallucinations, autonomous-agents, harness]
created: 2026-11-27
updated: 2026-11-27
status: stable
---

## 1. Resumen Ejecutivo

La experimentación práctica en el stack de agente autónomo local (Vixl IDE + LiteLLM + Ollama + FastMCP) permitió evaluar de forma empírica la capacidad de un modelo de visión multimodal compacto (`qwen3-vl:8b-instruct`) frente a tareas de análisis de imágenes reales. Aunque la infraestructura de ejecución (STDIO JSON-RPC, proxy OpenAI y paso de herramientas) operó con éxito de extremo a extremo, los resultados evidenciaron una barrera fundamental de precisión: **la alucinación semántica de segundo orden en modelos de 8B**.

Este documento analiza las limitaciones intrínsecas de los modelos locales compactos para tareas de visión, la necesidad de verificación humana continua (*Human-in-the-Loop*) y por qué un harness 100% local basado en modelos 8B no puede sustituir de forma autónoma y no supervisada a herramientas de frontera como Claude Code, GitHub Copilot o Antigravity IDE.

---

## 2. Caso de Estudio Empírico: Análisis del Logo de Microsoft Azure

Durante la prueba de validación, se suministró al modelo el archivo de imagen oficial `C:\Users\lenin\Documents\Images\Logos\Microsoft_Azure.svg.png` solicitando:
> *"Describe detalladamente el logo, incluyendo su forma, colores y cualquier texto visible."*

### 2.1. Desempeño Sensorial (Detección de Bajo Nivel) — Aprobado
El modelo procesó los tensores visuales con notable exactitud morfológica y cromática:
* **Forma:** Identificó una letra "A" mayúscula estilizada, tridimensional, compuesta por paneles cruzados con sensación de capas superpuestas y esquinas redondeadas.
* **Color:** Detectó con precisión milimétrica la paleta de azules, distinguiendo el azul marino profundo en la base izquierda y el azul cielo/cian brillante en la sección superior derecha.
* **Texto:** Reconoció correctamente la ausencia de tipografía adicional en el isotipo.

### 2.2. Fallo de Clasificación Semántica (Razonamiento de Alto Nivel) — Alucinación Crítica
A pesar de la correcta extracción visual, el modelo concluyó categóricamente:
> *"El logo que se muestra es el de Adobe... Este diseño es el logo principal de Adobe, utilizado ampliamente en su branding global para representar herramientas de diseño como Photoshop e Illustrator."*

```text
[ Imagen Real: Azure ] ──► [ Detección: Letra 'A' + Color Azul ] ──► [ Atajo Heurístico: "A" = Adobe ] ──► [ Alucinación ]
                                                                                   │
                                                          (Ignora que Adobe es rojo/blanco
                                                           y que Azure es el logo azul)
```

### 2.3. Corrección Solo Mediante Confrontación Humana
Cuando el usuario intervino en el chat preguntando:
> *"¿Adobe usa Azul en su logo? ¿No será de Azure (Microsoft)?"*

El modelo rectificó de inmediato su postura:
> *"Sí, el logo de Microsoft Azure utiliza azules como parte principal de su paleta de colores... Por lo tanto, el logo pertenece a Microsoft Azure, no a Adobe."*

---

## 3. Factores Técnicos de la Alucinación en VLMs de 8B

1. **Atajos Heurísticos y Sesgo de Frecuencia:** En el corpus de preentrenamiento, las menciones a logotipos con la letra "A" estilizada en empresas de software están fuertemente dominadas por Adobe. El modelo priorizó la asociación estadística ("A" en software = Adobe) por encima de la verificación de la paleta corporativa.
2. **Carencia de Razonamiento Verificativo Interno:** Los modelos 8B carecen de mecanismos profundos de auto-consistencia o verificación cruzada perceptual frente a su base de conocimiento factual.
3. **Desconexión entre Metadatos y Visión:** A pesar de que la ruta del archivo contenía explícitamente `Microsoft_Azure.svg.png`, el modelo de visión operó únicamente sobre los píxeles sin correlacionar el nombre del archivo del sistema anfitrión.

---

## 4. Impacto en Harnesses Autónomos: La Paradoja de la Verificación

El objetivo de un **harness autónomo** es delegar tareas de ingeniería de software de principio a fin sin requerir supervisión paso a paso. Sin embargo, el comportamiento observado introduce una paradoja operativa:

```text
       Harness Autónomo Teórico                   Harness Local 8B Real
       ┌────────────────────────┐                ┌────────────────────────┐
       │ Tarea                  │                │ Tarea                  │
       │   │                    │                │   │                    │
       │   ▼                    │                │   ▼                    │
       │ Ejecución Autónoma     │                │ Ejecución Local (8B)   │
       │   │                    │                │   │                    │
       │   ▼                    │                │   ▼                    │
       │ Código / Artefacto     │                │ Alucinación Parcial    │
       │   Listo                │                │   │                    │
       └────────────────────────┘                │   ▼                    │
                                                 │ ⚠️ Verificación Humana  │
                                                 │    Obligatoria         │
                                                 │   │                    │
                                                 │   ▼                    │
                                                 │ Re-preguntas / Parches │
                                                 └────────────────────────┘
```

### Consecuencias para el Desarrollo:
* **Pérdida de Autonomía Real:** Si el desarrollador debe auditar manualmente cada afirmación, lectura de diagramas o inspección de capturas de pantalla, el ahorro de tiempo se anula por la sobrecarga cognitiva de revisión.
* **Riesgo en Decisiones Críticas de Código:** Un agente que confunde dependencias, marcas o librerías basadas en suposiciones erróneas puede introducir dependencias incorrectas, romper integraciones en la nube (ej. confundir SDK de Azure con Adobe Creative SDK) o generar configuraciones inseguras.

---

## 5. Matriz Comparativa: Modelos Locales 8B vs Modelos de Frontera Cloud

| Criterio | Modelo Local 8B (`qwen3-vl:8b`) | Modelo Cloud de Frontera (Claude 3.5 Sonnet / Gemini 2.0 Flash) |
| :--- | :--- | :--- |
| **Consumo de Recursos** | 6.5 GB VRAM (bloquea otros modelos) | 0 GB VRAM local (llamada API ligera) |
| **Tiempo de Inferencia** | 30 a 55 segundos | 1.5 a 4 segundos |
| **Precisión Semántica** | Media-Baja (vulnerable a alucinaciones) | Alta-Muy Alta (grounding riguroso) |
| **Confiabilidad Autónoma** | Baja (requiere validación paso a paso) | Alta (apto para workflows desatendidos) |
| **Costo Monetario** | 0 USD (100% gratuito local) | Micro-centavos por llamada (o capas gratuitas) |
| **Privacidad** | 100% en máquina local (cero fugas) | Datos viajan a centros de datos de proveedores |

---

## 6. Recomendaciones Estratégicas para el Ecosistema

1. **Arquitectura Híbrida Inteligente:**
   * Utilizar modelos locales (8B) exclusivamente para tareas **deterministas y sintácticas**: formateo de código, linting, generación de docstrings, refactorizaciones simples y consultas semánticas locales donde exista una suite de tests automatizada que valide el resultado de forma binaria.
   * Reservar las tareas de **visión compleja, arquitectura, diseño de bases de datos y orquestación multi-archivo** para modelos de frontera (a través de APIs gratuitas de Gemini Flash o tokens de proveedores), donde la tasa de error es mínima.
2. **Regla de Oro en Harnesses Locales:**
   * Nunca asumir una salida de un modelo local de 8B como verdad canónica sin una prueba de compilación, ejecución de tests unitarios o confirmación explícita del usuario.


================================================================================
# FILE: wiki/concepts/strata-vs-ollama-inference.md
================================================================================

# Strata vs Ollama: Análisis Arquitectónico e Inferencia MoE en Hardware Restringido

## 1. Visión General de Strata
**Strata** (`Niko1221/Strata` y bifurcaciones como `Strata-GLM`) es un motor de inferencia de alto rendimiento desarrollado en **C++20** sobre el ecosistema `llama.cpp` y `ggml`. Prescinde por completo del intérprete de Python, PyTorch o TensorFlow en la ruta de inferencia, eliminando la contención por el GIL (*Global Interpreter Lock*) y la fragmentación de memoria.

Su propósito fundamental es la ejecución eficiente de modelos masivos de arquitectura **Mixture-of-Experts (MoE)** —tales como **Qwen3.8-Flash-Next** (125B parámetros totales, 24,576 expertos, 10 activos / ~6B efectivos por token) o **GLM-5.3-Flash** (320B)— en hardware accesible.

```text
               ┌────────────────────────────────────────────────────────┐
               │             Jerarquía de Memoria de Strata             │
               └────────────────────────────────────────────────────────┘
                                           │
         ┌─────────────────────────────────┼─────────────────────────────────┐
         ▼                                 ▼                                 ▼
   [Tier 1: VRAM GPU]             [Tier 2: Host RAM Arena]          [Tier 3: NVMe Page Cache]
   - Capas compartidas            - Espacio anclado (mlock)         - Tabla n-gram 28.8 GB
   - Atención y router            - Todos los expertos enrutados    - Búsqueda no matricial
   - Caché de expertos activos    - Cómputo CPU paralelo (SIMD)     - Mapeo directo de páginas
```

---

## 2. Ventajas Arquitectónicas frente a Ollama / llama.cpp Tradicional

| Característica | **Strata** | **Ollama / llama.cpp** |
| :--- | :--- | :--- |
| **Enfoque de Diseño** | Ultra-especializado en MoE dispersos gigantes (125B a 320B). | Motor generalista para decenas de arquitecturas densas (1B a 70B). |
| **Gestión de Expertos** | Caché dinámico en VRAM + arena de RAM fija + ejecución paralela GPU/CPU. | Carga estática de capas en GPU/RAM o descarga completa secuencial. |
| **Aceleración Algorítmica** | Multi-Token Prediction (MTP) especulativo (1.6x a 1.8x), Prompt Lookup Cache y Chunked Prefill. | Autoregresión estándar token por token; soporte MTP limitado o manual. |
| **Cuantización Avanzada** | Cuantización GSQ-RCO (IQ2_XS, IQ3_S) garantizando 4 bits mínimos en caches. | Cuantizaciones k-quants tradicionales (Q4_K_M, Q5_K_M, Q8_0). |
| **Throughput Reportado** | 60 a 140+ tokens/segundo en GPUs de consumo (RTX 3090/4090/5070 con 64 GB RAM). | 15 a 35 tokens/segundo en arquitecturas MoE comparables. |
| **APIs Expuestas** | Endpoints nativos compatibles con OpenAI, Anthropic Messages y servidor MCP integrado. | API nativa de Ollama y emulación OpenAI. |

---

## 3. Viabilidad y Requerimientos en el HP ProLiant ML150 G6

El análisis de compatibilidad frente a las especificaciones del nodo servidor revela cuatro condiciones determinantes:

1. **Conjunto de Instrucciones del Procesador (SSE4.2 vs AVX2/AVX-512):**
   * Strata compila sus kernels de CPU para AVX-512 y AVX2.
   * El procesador **Intel Xeon E5504 (Nehalem LGA1366)** carece de AVX y AVX2, limitándose a **SSE4.2**.
   * Los binarios precompilados arrojan de inmediato `Illegal instruction (core dumped)`. Requeriría compilación manual con banderas `-DLLAMA_AVX=OFF -DLLAMA_AVX2=OFF`.
2. **Capacidad de Memoria Física (8 GB actuales vs 32–64 GB mínimos):**
   * Strata exige anclar (`mlock`) todos los pesos de los expertos en memoria física, rechazando el mapeo perezoso bajo demanda.
   * Modelos MoE comprimidos requieren un mínimo absoluto de 32 GB a 64 GB de RAM. En 8 GB de RAM, la ejecución falla por agotamiento de memoria (**OOM Killer**).
3. **Almacenamiento (Discos SAS 15K RPM vs NVMe):**
   * El desacople de la tabla n-gram (28.8 GB) asume lecturas aleatorias ultrarrápidas sobre bus PCIe/NVMe. En discos rotacionales SAS, los tiempos de búsqueda mecánica degradan la latencia.
4. **Ausencia de GPU Dedicada:**
   * Sin acelerador gráfico con VRAM para alojar la atención y el router, todo el flujo recae en el bus QPI de memoria DDR3 de 800 MHz.

---

## 4. Estrategia Híbrida Recomendada para Xeon Nexus Sentinel

* **En el Servidor HP ProLiant (Bare-Metal Headless):**
  * Mantener **`llama.cpp` nativo optimizado para SSE4.2** (o Ollama ligero).
  * Desplegar modelos densos de 1B a 3B (**Llama-3.2-1B-Instruct**, **Qwen2.5-1.5B** en cuantización `Q4_K_M`) que ocupan entre 1.1 GB y 2.2 GB de RAM, permitiendo inferencias locales rápidas de 12 a 18 tokens/s y dejando libres 5 GB de RAM para el daemon y HugePages de RandomX.
* **Evolución Futura para Habilitar Strata:**
  1. Instalar los 3 módulos RAM restantes y ampliar el servidor a 48 GB DDR3 ECC (máximo por CPU).
  2. Incorporar una tarjeta gráfica PCIe de consumo (ej. NVIDIA RTX 3060 12GB o superior) con alimentación adaptada.
  3. Desplegar Strata mediante su contenedor Docker oficial para servir APIs OpenAI/Anthropic hacia la red interna.


================================================================================
# FILE: wiki/guides/README.md
================================================================================

---
type: concept
title: "Guías Operativas del Ecosistema (wiki/guides/)"
description: "Índice de guías paso a paso para operación, despliegue y mantenimiento de Xeon-Nexus-Sentinel"
tags: [guides, operations, index]
created: 2026-12-02
updated: 2026-12-02
---

# Guías Operativas (`wiki/guides/`)

Este directorio agrupa guías prácticas paso a paso separadas de la teoría (`wiki/concepts/`) y de la arquitectura de servicios (`wiki/systems/`).

- Para configuración remota de Windows 11 y AlmaLinux 9, véase [remote-admin-setup-scripts.md](../systems/remote-admin-setup-scripts.md).
- Para enrolamiento Tailscale del HP ProLiant (AlmaLinux 9), véase [tailscale-proliant-enrollment.md](tailscale-proliant-enrollment.md).
- Para despacho de prompts y perfiles en Android, véase [remote-prompt-dispatch.md](../systems/remote-prompt-dispatch.md).
- Para operación remota continua de la laptop Windows 11 (energía, Windows Update, `validar-remoto.ps1` y `aplicar-energia.ps1`), véase [remote-operations-windows11-laptop.md](remote-operations-windows11-laptop.md).


================================================================================
# FILE: wiki/guides/tailscale-proliant-enrollment.md
================================================================================

---
type: guide
title: "Guía de Enrolamiento Tailscale para HP ProLiant ML150 G6 (AlmaLinux 9)"
description: "Procedimiento reproducible y rollback para unir el servidor HP ProLiant al tailnet privado sin abrir puertos públicos"
tags: [tailscale, almalinux9, hp-proliant, guide, rollback, security]
created: 2026-12-02
updated: 2026-12-02
---

# Guía de Enrolamiento Tailscale — HP ProLiant ML150 G6 (`hp-proliant-ml150-g6`)

> **Estado actual:** `BLOCKED_PENDING_HARDWARE` (véase [hp-server-node.md](../entities/hp-server-node.md#6-estado-de-enrolamiento-2026-12-02--bloqueado)). Ejecutar esta guía únicamente cuando el servidor esté encendido y con acceso SSH LAN verificado.

## 1. Prerrequisitos y Reglas de Seguridad

- No abrir puertos públicos ni modificar `firewalld` sin aprobación explícita.
- No almacenar authkeys ni tokens en archivos rastreados por Git.

## 2. Procedimiento Reproducible

1. **Auditoría previa (sin cambios):**
   ```bash
   bash server/scripts/setup-remote-admin-almalinux.sh --check-only
   ```
2. **Instalar y activar Tailscale en AlmaLinux 9:**
   ```bash
   sudo dnf config-manager --add-repo https://pkgs.tailscale.com/stable/rhel/9/tailscale.repo
   sudo dnf install -y tailscale
   sudo systemctl enable --now tailscaled
   sudo tailscale up --hostname=hp-proliant-ml150-g6
   ```
3. **Exponer `ollama-agent` solo dentro del tailnet (si corre en el nodo):**
   ```bash
   sudo tailscale serve --bg --https=443 http://127.0.0.1:8765
   ```
4. **Validación bidireccional (`<= 5s`):**
   ```bash
   tailscale status
   tailscale ping --c 3 freelance-work
   curl --max-time 5 -I https://hp-proliant-ml150-g6.<tailnet>.ts.net/api/models
   ```

## 3. Rollback

Si el nodo no enruta correctamente o se requiere aislarlo de inmediato:

```bash
sudo tailscale serve reset
sudo tailscale down
```


================================================================================
# FILE: wiki/guides/remote-operations-p0-p2-checklist.md
================================================================================

---
type: guide
title: "Checklist Operativo Remoto (P0–P2): Next.js, Tailscale, dsh y HP ProLiant"
description: "Guía vigente y condensada para operar el plano de control privado, levantar servicios tras reinicio, integrar el HP ProLiant (Fase P2) y mitigar riesgos operativos."
tags: [runbook, operations, tailscale, nextjs, ollama-agent, dsh, almalinux, checklist]
created: 2026-12-20
updated: 2026-12-20
status: active
sources:
  - wiki/raw/runbook-operacion-remota-p0-p2-nextjs-ia.md
related:
  - wiki/concepts/unified-remote-ai-agent-stack.md
  - wiki/concepts/dsh-litellm-troubleshooting-and-quirks.md
  - wiki/systems/local-services-control-panel.md
  - wiki/guides/tailscale-proliant-enrollment.md
---

# Checklist Operativo Remoto (P0–P2)

Síntesis vigente del runbook histórico [runbook-operacion-remota-p0-p2-nextjs-ia.md](../raw/runbook-operacion-remota-p0-p2-nextjs-ia.md). Las fases **P0–P1** y la suite **`BDD-1`..`BDD-9`** ya quedaron validadas el `2026-12-20` (commit `17e1c66`, ver `wiki/log.md`).

---

## 1. Planos de control Zero Trust

1. **Plano 1 — Observabilidad pública (Next.js + Render + Supabase Postgres 17):** telemetría agregada (`llm_usage_hourly`, `agent_runs`, `container_traffic_daily`, `myst_node_daily`). **Nunca** transporta prompts, código ni credenciales.
2. **Plano 2 — Control privado (`Tailscale Serve`, `tailnet only`, sin Funnel):**
   - `https://<nodo>.<tailnet>.ts.net` → `127.0.0.1:8765` (`ollama-agent`, auth Bearer).
   - `https://<nodo>.<tailnet>.ts.net:8443` → `127.0.0.1:3080` (`dsh web`).
3. **Plano 3 — Inferencia local/unificada (Windows 11):** `LiteLLM Proxy (:4000)` + `Ollama (:11434)` alcanzables desde WSL2 en `127.0.0.1` (`networkingMode=mirrored`).

---

## 2. Arranque rápido tras reinicio o cancelación de daemons

En **WSL2**:

```bash
# 1. Pre-chequeo rápido (timeouts cortos obligatorios)
curl -s --max-time 5 -o /dev/null -w "ollama-agent :8765 -> HTTP %{http_code}\n" 127.0.0.1:8765/api/models
curl -s --max-time 5 -o /dev/null -w "LiteLLM      :4000 -> HTTP %{http_code}\n" 127.0.0.1:4000/health/liveliness
curl -s --max-time 5 -o /dev/null -w "Ollama       :11434 -> HTTP %{http_code}\n" 127.0.0.1:11434/api/version

# 2. Levantar ollama-agent sin heredar tokens viejos de la shell
env -u OLLAMA_AGENT_TOKEN bash scripts/start-ollama-agent.sh

# 3. Levantar dsh web (elegir una sola forma según el perfil):
#    Perfil custom (SIN subcomando `web`):
dsh --profile web-0.3-test --no-open \
  --public-url "https://<nodo>.<tailnet>.ts.net:8443" \
  --trusted-host "<nodo>.<tailnet>.ts.net:8443"
#    Perfil default (CON subcomando `web`, ej. wrapper start-dsh-clean.sh):
dsh web --no-open \
  --public-url "https://<nodo>.<tailnet>.ts.net:8443" \
  --trusted-host "<nodo>.<tailnet>.ts.net:8443"
```

*Resultado esperado:* `ollama-agent` responde `401` sin token y `200` con `Authorization: Bearer`, `LiteLLM` y `Ollama` responden `200`, y `tailscale serve status` muestra `:443` → `:8765` y `:8443` → `:3080` sin Exit Node.

### Verificación de contratos verificados (`ollama-agent` ↔ `dashboard`)
- `POST /api/agents/jobs` (`202 Accepted`) y `DELETE /api/agents/jobs/{job_id}` devuelven `{"job": ...}` (`main.py` y `dashboard/src/lib/ollama.ts` alineados).
- `GET /api/models` expone los 6 alias `litellm:*` configurados en `DEFAULT_LITELLM_MODELS`.
- `GET /api/services` devuelve los 5 servicios allowlisted (`packetstream`, `earnapp`, `telemetry-watcher`, `dsh-web`, `ai-sync`).
- Guardar en `AgentRunsPanel.tsx` solo la URL base limpia `https://<nodo>.<tailnet>.ts.net:8443` (**sin** token en URL ni en `localStorage`).

---

## 3. Fase P2 pendiente — HP ProLiant (`AlmaLinux 9`)

1. Copiar `server/scripts/setup-remote-admin-almalinux.sh` al HP ProLiant desde PowerShell (`scp`).
2. Auditar en solo lectura: `sudo bash /tmp/setup-remote-admin-almalinux.sh --check-only`.
3. Aplicar endurecimiento con la IP Tailscale del móvil Android:
   ```bash
   sudo bash /tmp/setup-remote-admin-almalinux.sh --apply --phone-ip 100.x.x.x
   ```
4. Validar SSH (ED25519) y Cockpit HTTPS (`https://<ip-tailscale-hp>:9090`) desde datos móviles 4G/5G con Tailscale activo.
5. *(Opcional)* Desplegar un segundo perfil `ollama-agent` bajo **usuario sin privilegios** (nunca reutilizar `collector.py`, que corre como `root`).

---

## 4. Mitigación continua de riesgos

| Riesgo | Mitigación |
| :--- | :--- |
| **Token expuesto o desincronizado** | Rotar `OLLAMA_AGENT_TOKEN` en `.env`, `%LOCALAPPDATA%\Xeon-Nexus-Sentinel\ollama-agent.token` y Chrome Android; reiniciar con `env -u OLLAMA_AGENT_TOKEN bash scripts/start-ollama-agent.sh`. |
| **Rate limits (`429`) en nube gratuita** | Mantener `dsh_runner.py` en **1 worker secuencial** (~40 RPM NIM compartidos; cuello **8K TPM** en Groq). |
| **Cold start en Render Free** | El primer `GET /api/health` tras 15 min inactivo tarda ~60 s; evitar reintentos agresivos. |
| **Contadores RX/TX (`docker.sock:ro`)** | No recrear `packetstream`/`earnapp` innecesariamente para preservar deltas en `watcher-state/state.json`. |
| **IP residencial de ingresos pasivos** | Mantener **Exit Node desactivado** en Tailscale para MystNodes (`localhost:4449`), PacketStream y EarnApp. |
| **Tag de modelo Ollama local** | Ambos tags (`qwen3:8b-8k` y `qwen3:8b-agent`) se han usado en pruebas; confirmar siempre `ollama list` / `/api/ps` antes de diagnósticos. |


================================================================================
# FILE: wiki/guides/common-operations-prompts-and-executors.md
================================================================================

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


================================================================================
# FILE: wiki/guides/remote-operations-windows11-laptop.md
================================================================================

---
type: guide
title: "Operación Remota en Laptop Windows 11: Energía, Windows Update, Antigravity y Next.js"
description: "Guía modular para dejar la laptop Windows 11 lista para operación remota continua (Antigravity Remote Control y Next.js en Render + LiteLLM/dsh/Ollama/NIM/Groq), con scripts de validación y energía, pausa de Windows Update, prueba móvil y riesgos."
tags: [windows11, powercfg, windows-update, tailscale, antigravity, nextjs, render, litellm, dsh, ollama, remote-operations]
created: 2026-12-20
updated: 2026-12-20
status: active
related:
  - wiki/guides/remote-operations-p0-p2-checklist.md
  - wiki/guides/common-operations-prompts-and-executors.md
  - wiki/systems/remote-admin-setup-scripts.md
  - wiki/entities/windows-laptop-node.md
---

# Operación Remota en Laptop Windows 11

Guía práctica para mantener la estación **Windows 11 + WSL2** disponible para desarrollo y monitoreo remoto sin suspensiones, hibernaciones ni reinicios inesperados por actualizaciones.

---

## 1. Objetivo de las dos herramientas de operación remota

1. **Antigravity IDE (`Remote Control`):** aprovechando su **cuota semanal** para tareas de arquitectura, cambios multi-archivo, revisión de diffs, commits y coordinación de Windows 11 + WSL2 desde el teléfono o un navegador remoto.
2. **Dashboard Next.js (GitHub Pages / Render):** plano de observabilidad (Cloud Relay con JWT) y control privado por **Tailscale Serve (`tailnet only`)** conectado a **LiteLLM (`:4000`)**, **DeepSeek Harness (`dsh`, `:3080` → `:8443`)**, **Ollama local (`:11434`)**, **NVIDIA NIM** y **Groq** (capa gratuita), ideal para consultas rápidas, `propose_diff`, control de servicios allowlisted y jobs secuenciales `dsh`.

---

## 2. Prevención de reinicios por Windows Update (acción manual)

Windows no permite pausar completamente las actualizaciones de forma fiable solo por script en todas las ediciones; requiere configuración manual en la UI:

1. Abrir **Configuración → Windows Update**.
2. En **Pausar actualizaciones**, extender la pausa **hasta después del 28 de diciembre de 2026** (repetir si se aproxima la fecha límite).
3. En **Opciones avanzadas → Horas activas**, habilitar ajuste manual cubriendo la ventana diaria principal de trabajo (ejemplo actual detectado: `ActiveHoursStart: 8`, `ActiveHoursEnd: 1`, `IsActiveHoursEnabled` sin definir explícitamente → activarlo).
4. En **Opciones avanzadas**, desactivar **Reinicio lo antes posible si es necesario para instalar una actualización** y verificar que no exista aviso de reinicio pendiente.

---

## 3. Comandos PowerShell: validación y energía

### A. Validación de solo lectura (`validar-remoto.ps1`)
Revisa en una sola pasada: reinicio pendiente (CBS/WU/`PendingFileRenameOperations`), pausa de Windows Update y horas activas, energía (`STANDBYIDLE`, `VIDEOIDLE`, `LIDACTION`), servicio/procesos clave (`Tailscale`, `Antigravity`, `ollama`, `litellm`, `dsh`), puertos locales (`4000`, `8443`, `8765`, `11434`, `3080`), estado de `tailscale` / `tailscale serve`, conectividad TCP a `1.1.1.1:443`, adaptadores activos y estado Git.

```powershell
powershell -ExecutionPolicy Bypass -File .\validar-remoto.ps1
```

*Notas prácticas:*
- Si `LIDACTION` aparece vacío con `powercfg /query`, consultar con **`powercfg /qh SCHEME_CURRENT SUB_BUTTONS LIDACTION`** (en algunos planes como `Gaming` está oculto por defecto).
- En la sección 8, en este equipo el repo vive en WSL2 (`\\wsl.localhost\ubuntu-20.04\home\merolhack\fl\xeon-nexus-sentinel`), no en `$env:USERPROFILE\fl\xeon-nexus-sentinel`.
- Los puertos de servicios dentro de WSL2 (`8765` `ollama-agent`, `3080` `dsh web`) pueden no aparecer en `Get-NetTCPConnection` de Windows aunque respondan por Tailscale Serve o dentro de WSL2.

### B. Aplicar política de energía con corriente (`aplicar-energia.ps1`)
Reversible en **Configuración → Sistema → Energía y batería**:

```powershell
powercfg /x monitor-timeout-ac 0
powercfg /x standby-timeout-ac 0
powercfg /x hibernate-timeout-ac 0
powercfg -setacvalueindex SCHEME_CURRENT SUB_BUTTONS LIDACTION 0
powercfg -SetActive SCHEME_CURRENT
```

---

## 4. Interpretación de resultados y línea base verificada (2026-12-20)

Regla de lectura de `powercfg`: **`Current AC Power Setting Index: 0x00000000`** significa **Nunca / No hacer nada** con cargador conectado (CA).

| Parámetro (plan `Gaming`) | Antes | Después | Significado |
| :--- | :---: | :---: | :--- |
| `STANDBYIDLE` (CA) | `0x00000000` | `0x00000000` | Suspensión = **Nunca** |
| `HIBERNATEIDLE` (CA) | — | `0x00000000` | Hibernación = **Nunca** |
| `VIDEOIDLE` (CA) | `0x00000384` (900 s / 15 min) | **`0x00000000`** | Apagado de pantalla = **Nunca** |
| `LIDACTION` (CA, vía `/qh`) | oculto en `/query` | **`0x00000000`** | Cerrar tapa = **No hacer nada** *(batería DC sigue en `0x00000001` = Suspender)* |

Estado adicional observado en la misma corrida:
- **Reinicio pendiente:** `OK` (sin reinicio pendiente de WU/CBS; `PendingFileRenameOperations` presente).
- **Windows Update:** **`PauseUpdatesExpiryTime: 2027-01-06T03:43:36Z`** (**completado** — pausado más allá del `28 dic 2026`), `ActiveHoursStart: 8`, `ActiveHoursEnd: 17`.
- **Tailscale:** servicio `Running` (`Automatic`), 2 nodos activos (`windows` + `android`), `tailscale serve` configurado `tailnet only` (`:443` → `:8765`, `:8443` → `:3080`).
- **Suite E2E BDD en producción (`2026-12-20 21:49`, `12/12 PASS`, `17 s`):** Render `/api/health` `200` (`0.3 s`, `supabase=True`, JWT `401`), LiteLLM `:4000` `200`, Ollama `:11434` `200`, Tailscale Serve `401` sin auth, `/api/models` (`6` `litellm:*`), `/api/services` (`5` servicios, `dsh-web: running`), `/api/cbm/projects` (`22`), allowlist `403`, `/api/agents/jobs` (`16` repos), job `dsh` real (`202` → `cancelled`, `rc=-15`) y `/api/chat` `propose_diff` SSE (`stack=python`).
- **Red:** salida TCP `1.1.1.1:443` → `True` (`Wi-Fi` `136 Mbps`, `Ethernet 2` `1 Gbps`).

---

## 5. Prueba remota desde celular con datos móviles (4G/5G)

1. Desactivar Wi-Fi en el teléfono Android (quedar solo con **datos móviles**) y confirmar **Tailscale** conectado (**sin Exit Node** en la laptop para no alterar IPs residenciales de ingresos pasivos).
2. Abrir **Antigravity Remote Control** y confirmar respuesta en una sesión activa.
3. Abrir el **dashboard Next.js** (GitHub Pages / Render), conectar el perfil del agente por `https://<tu-nodo>.<tailnet>.ts.net` y comprobar:
   - `GET /api/models` (`HTTP 200`, 6 alias `litellm:*`).
   - `GET /api/services` (`HTTP 200`, estado de los 5 servicios allowlisted).
   - Acceso a `https://<tu-nodo>.<tailnet>.ts.net:8443` (`dsh web`, sin guardar `?token=` en el navegador ni en la wiki).
4. Cerrar la tapa de la laptop conectada a corriente durante 2–3 minutos y repetir el paso 3 para confirmar que sigue viva sin suspenderse.

---

## 6. Riesgos operativos y mitigaciones

| Riesgo | Impacto | Mitigación |
| :--- | :--- | :--- |
| **Corte de luz** | Apagado abrupto o agotamiento de batería (al pasar a DC `LIDACTION` suspende) | Mantener cargador conectado; considerar no-break (UPS) para módem + laptop si habrá ausencias largas. |
| **Caída de Internet / ISP** | Pérdida de Tailscale, Remote Control y APIs cloud | Si hay conexión por cable (`Ethernet 2`), preferirla sobre Wi-Fi para estabilidad; `ollama` local sigue funcionando en LAN si aplica. |
| **Sobrecalentamiento (tapa cerrada)** | Throttling térmico o daño en pantalla/teclado al operar bajo carga GPU (`RTX 4060`) | Si `VIDEOIDLE=0` y la tapa se cierra, vigilar ventilación (base elevada, salidas despejadas), reducir brillo al mínimo o dejar la tapa entreabierta durante inferencia prolongada. |
| **Reinicio automático de Windows Update** | Cierra `LiteLLM`, `Ollama`, `Antigravity` y sesiones WSL2 | Pausar actualizaciones hasta después del `28 dic 2026`, activar Horas activas y desactivar reinicio automático. |


================================================================================
# FILE: wiki/synthesis/README.md
================================================================================

---
type: concept
title: "Síntesis Transversales del Proyecto (wiki/synthesis/)"
description: "Índice de síntesis comparativas y análisis transversales entre hardware, nube y modelos de IA"
tags: [synthesis, architecture, index]
created: 2026-12-02
updated: 2026-12-19
---

# Síntesis Transversales (`wiki/synthesis/`)

Este directorio concentra comparativas entre múltiples sistemas y decisiones de arquitectura transversales.

- Para gobernanza de tokens y cuotas entre proveedores, véase [token-orchestration-and-budget.md](../concepts/token-orchestration-and-budget.md).
- Para evaluación de ejecución Docker y Fase 2, véase [remote-workspace-jobs-and-docker-testing.md](../systems/remote-workspace-jobs-and-docker-testing.md).
- Para auditoría semanal de telemetría JSONL (2026 W49), véase [weekly-telemetry-audit-2026-w49.md](weekly-telemetry-audit-2026-w49.md).
- Para evolución e indicadores de telemetría e integración con DeepSeek harness (`dsh`), véase [telemetry-evolution-and-external-consumers.md](telemetry-evolution-and-external-consumers.md).


================================================================================
# FILE: wiki/synthesis/weekly-telemetry-audit-2026-w49.md
================================================================================

---
type: synthesis
title: "Auditoría Semanal de Telemetría JSONL — 2026 W49"
description: "Resumen de consumo por proveedor/modelo, latencias, tasa de fallback y recomendaciones tras P2 y P3.2"
tags: [telemetry, audit, tokens, quota, fallback]
created: 2026-12-02
updated: 2026-12-02
---

# Auditoría Semanal de Telemetría JSONL — 2026 W49

Generado en modo solo lectura con `scripts/audit-telemetry.py --days 7 --format markdown` sobre `%LOCALAPPDATA%\Xeon-Nexus-Sentinel\logs\agent-telemetry.jsonl`.

## 1. Métricas Consolidadas (últimos 7 días)

- **Total de llamadas:** `51`
- **Tasa de fallback:** `11.76%` (`6` reintentos; todos en `ollama` y resueltos en 1 solo salto)
- **Truncamientos:** `0` — debido a la aplicación de la regla `1 artefacto = 1 llamada` y límites acotados de salida, sin solicitudes multi-artefacto.
- **Alertas de cuota <= 20%:** `0` reales — no hubo cuota real bajo umbral durante W49; la alerta `<= 20%` quedó verificada mediante el test unitario `test_telemetry_summary_endpoint_exposes_quota_alert` (simulando `quota_remaining_pct = 15.0` → `quota_alert: true` en JSONL y en `GET /api/telemetry/summary`).
- **Llamadas con rango granular `#L`:** `1`

## 2. Línea Base P2 vs P3 por Proveedor y Modelo

| Fase / Ventana | Proveedor | Modelo | Llamadas | Tokens In | Tokens Out | Latencia media (ms) | Reintentos |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| P2 (pruebas + local) | `groq` | `groq:openai/gpt-oss-120b` | 6 | 30 | 21 | 0.0 | 0 |
| P2 (pruebas + local) | `ollama` | `qwen3:8b-8k` / `qwen3:8b-agent` | 44 | 372 | 129 | ~28.6 (sim) / 3756.3 (local) | 6 |
| P2 (pruebas) | `ollama-local` | `qwen3:8b-8k` | 1 | 1 | 0 | 0.0 | 0 |
| P3 (W50 objetivo) | Todos | + `navegacion`, `stack`, `#L` | — | — | — | Por medir en tráfico real | Máx. 1 salto |

## 3. Latencia Media por Categoría

| Categoría | Latencia media (ms) |
| :--- | ---: |
| `arquitectura` | 0.0 |
| `boilerplate` | 0.0 |
| `edicion_codigo` | 28.6 |
| `secretos_offline` | 3756.3 |

## 4. Recomendaciones a la Matriz de Fallback (sin modificar `providers.py` en P3.3)

1. **Mantener el límite de 1 salto ante `429/529`:** Los `6` reintentos registrados en `ollama` corresponden a pruebas controladas de fallback y timeout; no hubo bucles.
2. **Evaluar `navegacion` en W50:** Si los prompts de `navegacion` sin archivos WSL consumen más latencia en `nvidia:lightning`, considerar priorizar `groq:openai/gpt-oss-120b` en una fase posterior.

## 5. Referencias

- Política y matriz: [token-orchestration-and-budget.md](../concepts/token-orchestration-and-budget.md)
- Índice maestro: [index.md](../index.md)


================================================================================
# FILE: wiki/synthesis/telemetry-evolution-and-external-consumers.md
================================================================================

---
type: synthesis
title: "Evolución de Telemetría, Indicadores de Mejora e Integración con DeepSeek Harness"
description: "Comparativa antes/después del ecosistema Xeon-Nexus-Sentinel (colectores, relay, Supabase, dashboard) y contrato de interoperabilidad para consumidores externos como DeepSeek harness (dsh)"
tags: [synthesis, telemetry, metrics, supabase, mystnodes, deepseek-harness, dsh, performance, kpi]
created: 2026-12-19
updated: 2026-12-19
status: stable
stale_after: 2027-06-19
sources:
  - resource: cloud-relay/app/main.py
    title: Cloud Relay API v1.2.0
  - resource: passive-income/watcher.py
    title: Colector unificado Docker + MystNodes TequilAPI
  - resource: wiki/systems/passive-income-bandwidth-sharing.md
    title: Stack passive-income y persistencia Supabase
  - resource: wiki/runbooks/dsh-litellm-multi-provider.md
    title: Runbook LiteLLM multi-provider para DeepSeek harness
---

# Evolución de Telemetría, Indicadores e Integración con Consumidores Externos

Síntesis modular para medir cómo ha mejorado la observabilidad de **Xeon-Nexus-Sentinel** y definir cómo compartir métricas con consumidores externos como **DeepSeek harness (`dsh`)**.

> Detalles operativos por componente:
> - Colector Docker/MystNodes: [passive-income-bandwidth-sharing.md](../systems/passive-income-bandwidth-sharing.md) y [passive-income/README.md](../../passive-income/README.md)
> - API Relay: [cloud-relay-api.md](../systems/cloud-relay-api.md)
> - Dashboard: [nextjs-dashboard.md](../systems/nextjs-dashboard.md)
> - Daemon AlmaLinux 9: [almalinux-daemon.md](../systems/almalinux-daemon.md)
> - Configuración de inferencia en `dsh`: [dsh-litellm-multi-provider.md](../runbooks/dsh-litellm-multi-provider.md)

---

## 1. Evolución de arquitectura e indicadores (Antes → Después)

| Dimensión | Estado inicial (2026-12-19 AM) | Estado actual (`904b60e`) | Mejora medible |
| :--- | :--- | :--- | :--- |
| **Ingesta daemon AlmaLinux (`collector.py`)** | `POST /api/telemetry` cada `5 s` | `interval_seconds: 30` | **17,280 → 2,880 POST/día (-83%)** |
| **Ingesta `telemetry-watcher` (`watcher.py`)** | Sin watcher; luego `60 s` fijo | Chequeo local `30 s`; `POST` cada `120 s` o inmediato en `status_changed` | **1,440 → 720 POST/día (-50%)** y alerta de caída en **≤ 30 s** |
| **Polling del dashboard (por pestaña)** | `5 s` (`/telemetry/latest`) + `10 s` (`/metrics`) siempre activos | **1 sola llamada** `GET /api/snapshot` cada `20 s`, pausada si `document.hidden` | **~18 req/min → 3 req/min (-83%)**; **0 req/min** en segundo plano |
| **Modelo multi-nodo (`TelemetryStore`)** | Un solo `_latest` global + plantilla falsa (`24 GB RAM / 8 cores`) | Mapa por `node_name` (máx. 20) + `online`/`age_seconds` real | Sin sobreescritura entre Windows 11 y AlmaLinux 9 |
| **Cobertura de servicios pasivos** | Sin monitoreo | `packetstream`, `earnapp` (deltas diarios persistentes) + `mystnodes` (TequilAPI `4050`, salud + MYST + sesiones 30d) | **0 → 3 plataformas** en un único POST |
| **Persistencia e históricos** | RAM volátil en Render (~8 min) | Supabase Postgres 17.12 (3 tablas de agregados, RLS solo `service_role`) + hidratación al arrancar | **0 min → histórico persistente** (365+ días en Free tier 500 MB) |
| **Dependencias añadidas** | — | Solo Python stdlib (`urllib`, `gzip` nativo en FastAPI) y React/Tailwind existentes | **0 paquetes nuevos**; RAM del relay < 70 MB |
| **Seguridad** | Riesgo de plantilla/borrador público en `route.ts` | `GET` con JWT, `hmac.compare_digest`, `sb_secret_...` solo en header `apikey`, `0` direcciones `0x` enviadas, `0 WARN` en Security Advisor | Superficie mínima verificada |

---

## 2. Línea base verificada en producción (2026-12-19 16:38 UTC)

| Indicador | Valor de referencia |
| :--- | :--- |
| Commit desplegado | `904b60e` (Render + GitHub Pages `1m3s` `success`) |
| `GET /api/health` | `healthy`, `supabase_enabled: true`, `devices_tracked: 1` hidratado al arrancar |
| `packetstream` (RX / TX hoy) | `866,035` / `937,246` bytes (`running`) |
| `earnapp` (RX / TX hoy) | `9,270,980` / `8,373,456` bytes (`running`) |
| `mystnodes` (`v1.42.0`, `running`) | uptime `378,399 s` (~4d 9h), servicios `5/5`, `15.118694 MYST` total, `3.959776` reclamable, `+11.166872` (30d), `130` sesiones |
| Migraciones Supabase (`schema_migrations`) | 3 exactas (`20261219160600`, `20261219160643`, `20261219163332`) |
| Codebase Memory | `2,241` nodos, `3,819` aristas |

### Progreso de obtención de métricas (hitos)
1. **Docker nativo + `state.json`:** paso de contadores acumulados volátiles a deltas diarios (`rx_today`/`tx_today`) con detección de recreación del contenedor y zona `UTC-6`.
2. **TequilAPI local de MystNodes:** hallazgo de `http://host.docker.internal:4050` accesible desde Docker enviando `Host: 127.0.0.1:4050` (anti-DNS-rebinding), obteniendo ganancias reales en **~0.27 s** sin scraping ni navegador.
3. **Hidratación en arranque:** ante reinicio de Render, el relay precarga el último estado desde Supabase para que el dashboard nunca quede vacío.

---

## 3. Contrato para enviar/exponer métricas a DeepSeek harness (`dsh`) y otros servicios

Los servicios externos (incluyendo **DeepSeek harness / `dsh`**, scripts de auditoría, alertas o futuros MCPs) **NO deben conectarse directo a Supabase ni recibir `SUPABASE_SECRET_KEY` / `METRICS_API_TOKEN`**. El único punto de lectura autorizado es el **Cloud Relay**.

### 3.1 Canal de lectura recomendado (pull autenticado)

```text
[DeepSeek harness (dsh) / Agente / Script]
   ├─ 1. POST https://xeon-nexus-cloud-relay.onrender.com/api/auth/login  → JWT (24h)
   ├─ 2. GET  /api/snapshot                 (estado en vivo multi-nodo + myst + contenedores)
   ├─ 3. GET  /api/metrics/history?days=7   (tráfico diario PacketStream / EarnApp)
   ├─ 4. GET  /api/myst/history?days=30     (evolución MYST, sesiones, tráfico 30d)
   └─ 5. GET  /api/telemetry/hourly?hours=168 (CPU, RAM, temp, IA vs minería)
```

### 3.2 Garantías del contrato JSON para agentes/LLMs
- **Compacto y cacheable:** respuestas gzipped (`≥ 500 B`); `Cache-Control: no-store` en `/api/snapshot` y `private, max-age=60` en históricos.
- **Sin datos sensibles:** nunca incluye direcciones `0x`, `channel_address`, `hermes_id`, `.env` ni tokens de sesión.
- **Semántica clara de disponibilidad:** cada nodo y dispositivo expone `online` (`bool`), `age_seconds` (`int | null`) y `hydrated` (`bool`), evitando que un agente alucine que un nodo apagado (ej. AlmaLinux 9) está activo.

### 3.3 Reglas operativas al consumir desde `dsh`
- Usar timeout explícito corto (`≤ 10 s`) y respetar el enfriamiento de Render Free (si ambos nodos estuvieran apagados, la primera petición puede tardar ~50 s).
- Cachear el JWT en memoria mientras no expire (no hacer login en cada llamada).
- Frecuencia recomendada para contexto agéntico: **bajo demanda** o `≤ 1` consulta cada `5 min` (suficiente para resúmenes y diagnóstico sin consumir egress).

### 3.4 Evolución futura (push / MCP)
1. **Tool MCP de solo lectura (`get_xeon_snapshot`):** envolver `/api/snapshot` para que `dsh` o Antigravity consulten el estado real del servidor e ingresos pasivos en una sola tool call.
2. **Webhook por transición de estado (`status_changed`):** reutilizar el disparador inmediato ya implementado en `watcher.py` para notificar caídas (`running → exited/offline`) a Telegram/Discord o a una cola de tareas de `dsh`.
3. **KPIs analíticos derivados (script sobre Supabase / API):**
   - `MYST / GB` diario en MystNodes (`delta earnings_total_myst / delta bytes`).
   - Tasa de disponibilidad real por dispositivo y por servicio (% de horas en `running`).
   - Alerta cuando `mystnodes.monitoring_status != "success"` durante > 24 h.
   - Relación `% tiempo IA activa` vs `% tiempo minería pausada` cuando AlmaLinux 9 esté en línea.


================================================================================
# FILE: wiki/raw/prompt-inicializacion-sistema-monitoreo-xeon.md
================================================================================

# Especificación de Arquitectura y Prompt de Inicialización: Ecosistema Híbrido Xeon-Nexus (IA, Criptominería y Telemetría Headless)

## 1. Identificación y Metadatos del Repositorio en GitHub

El proyecto se estructurará como un repositorio público centralizado bajo el perfil de GitHub del desarrollador `merolhack`. Este repositorio albergará la totalidad de la infraestructura de código: el frontend estático de visualización, la API REST de intermediación en la nube, los servicios de recolección de métricas para el servidor y la memoria estructurada del sistema para agentes de inteligencia artificial.

### Ficha Técnica del Repositorio

*   **Cuenta de GitHub**: `merolhack`
*   **Nombre del Repositorio**: `xeon-nexus-sentinel` (Alternativa sugerida: `xeon-mesh-monitor`)
*   **Visibilidad**: Pública (`Public`)
*   **Descripción del Repositorio**:
    > Panel de control Next.js en GitHub Pages para monitoreo y administración de un servidor HP ProLiant Xeon con AlmaLinux en modo headless, inferencia de IA local (Ollama/llama.cpp), criptominería CPU y microservicios REST en Python sobre plataformas SaaS gratuitas, con memoria de proyecto compilada bajo el estándar Google OKF v0.2 y el patrón Karpathy LLM Wiki.
*   **Temas Principales (GitHub Topics)**:
    `nextjs`, `github-pages`, `almalinux`, `intel-xeon`, `ollama`, `open-knowledge-format`, `llm-wiki`, `antigravity-ide`, `headless-server`, `cryptomining`, `fastapi`, `zero-cost-infrastructure`, `cockpit-linux`.
*   **Licencia del Proyecto**: MIT License.

---

## 2. Arquitectura General y Matriz de Integración del Stack

El ecosistema integra infraestructura física on-premises (servidor empresarial legado y estación de trabajo portátil Windows 11), modelos de lenguaje locales distribuidos, servicios en la nube sin costo financiero y un frontend web estático desplegado en GitHub Pages.

### Flujo de Datos y Conectividad entre Componentes

1.  **Capa de Presentación (GitHub Pages)**: Aloja la aplicación Next.js compilada como sitio puramente estático (`output: 'export'`). Presenta el panel de control con métricas en tiempo real y requiere autenticación mediante usuario y contraseña antes de desbloquear la interfaz.
2.  **Capa de Intermediación (SaaS Gratuito en la Nube)**: Un microservicio ligero en Python (desplegado en Koyeb, Zeabur o Render) actúa como API Gateway público seguro. Recibe las actualizaciones de telemetría emitidas desde la red local mediante peticiones HTTP autenticadas y las sirve bajo demanda al frontend de GitHub Pages.
3.  **Capa de Cómputo Local (Red Doméstica Privada)**:
    *   **Laptop Windows 11**: Funciona como entorno de desarrollo con Antigravity IDE, ejecuta modelos de lenguaje locales mediante Ollama y proporciona la consola de entrada/salida (teclado y pantalla) para interactuar con el servidor.
    *   **Servidor HP ProLiant ML150 G6**: Equipado con procesador Intel Xeon y AlmaLinux 9 Minimal (sin interfaz gráfica). Ejecuta tareas de cómputo en segundo plano: inferencia cuantizada con `llama.cpp`, minería de criptomonedas (RandomX) con aislamiento de recursos y recolección continua de telemetría de hardware.

### Matriz de Responsabilidades por Componente

La siguiente matriz detalla la distribución de funciones, las tecnologías de soporte y el entorno operativo asignado a cada componente del sistema:

| Componente | Plataforma / Entorno | Rol en el Ecosistema | Tecnologías y Protocolos |
| :--- | :--- | :--- | :--- |
| **Frontend Dashboard** | GitHub Pages (`merolhack.github.io`) | Visualización de telemetría, gráficas de rendimiento y consola de estado | Next.js 14+ (SSG), Tailwind CSS, TypeScript, Web Crypto API |
| **Cloud Relay API** | Koyeb / Zeabur / Render (Free Tier) | Ingestión de telemetría, almacenamiento en memoria y autenticación | Python 3.12, FastAPI, Uvicorn, JSON Web Tokens (JWT) |
| **Servidor Cómputo** | HP ProLiant ML150 G6 (Xeon) | Inferencia LLM en CPU, minería Monero/RandomX y telemetría de bajo nivel | AlmaLinux 9 Minimal, OpenSSH, Cockpit (puerto 9090), `llama.cpp`, XMRig, `numastat`, `turbostat` |
| **Nodo Workstation** | Laptop Windows 11 | Desarrollo agéntico, modelos locales y consola remota | Antigravity IDE, Ollama, PowerShell 7, OpenSSH Client, navegador web |
| **Memoria de Código** | Repositorio Git (`merolhack`) | Base de conocimiento compilada para navegación y consistencia del agente | Google OKF v0.2, Karpathy LLM Wiki (`raw/`, `wiki/`, `index.md`, `log.md`, `AGENTS.md`) |

---

## 3. Topología Física y Operación Headless sin Teclado ni Monitor Físicos

El servidor HP ProLiant carece de periféricos de entrada y salida propios. La administración se centraliza utilizando la pantalla y el teclado de la laptop con Windows 11 a través de mecanismos de red y gestión fuera de banda.

### 3.1. Esquema de Conexión de Red

La comunicación física entre los equipos a corta distancia (menos de 2 metros) se establece mediante dos opciones estructuradas:

*   **Enlace mediante Repetidor WiFi (Topología Recomendada)**:
    *   El repetidor WiFi se conecta de manera inalámbrica al router principal del hogar y expone dos puertos Ethernet RJ-45 independientes.
    *   El puerto Ethernet 1 se conecta a la tarjeta de red principal del servidor HP ProLiant para el tráfico general del sistema operativo AlmaLinux 9.
    *   El puerto Ethernet 2 se conecta al puerto de gestión remota **HP iLO 100i (BMC)** del servidor.
    *   La laptop Windows 11 se conecta por WiFi al repetidor en el mismo segmento de red local, obteniendo acceso transparente a la consola iLO, a la sesión SSH y a la salida hacia internet.
*   **Enlace Directo Alternativo por Cable de Red**:
    *   Si se opta por un cable Ethernet directo entre la laptop y el servidor, las tarjetas de red Gigabit modernas ejecutan la conmutación de señales automáticamente mediante Auto-MDIX (eliminando la necesidad de un cable cruzado tradicional).
    *   Se define una subred privada estática (por ejemplo, Laptop en `192.168.50.1` y Servidor en `192.168.50.2`), y Windows 11 comparte su conexión WiFi hacia el adaptador Ethernet mediante Internet Connection Sharing (ICS), asignando DHCP y salida web al servidor.

### 3.2. Estrategia de Consola: Teclado y Pantalla Virtuales

La ausencia de periféricos dedicados se resuelve mediante la siguiente jerarquía de acceso:

*   **Gestión Fuera de Banda (HP iLO 100i)**:
    *   El controlador BMC integrado en el servidor se mantiene energizado con la corriente de reserva del chasis (*standby power*), incluso con la máquina apagada.
    *   Permite controlar el encendido, apagado forzado o reinicio, y monitorear la salud de sensores de temperatura y ventiladores directamente desde el navegador web en Windows 11 ingresando a la IP del puerto iLO.
*   **Consola en Banda (OpenSSH y Cockpit)**:
    *   **OpenSSH**: Acceso nativo por terminal desde Windows Terminal o PowerShell (`ssh -i ~/.ssh/id_ed25519 admin@IP_SERVIDOR`). El teclado físico de la laptop actúa directamente como consola del servidor sin latencia perceptible.
    *   **Cockpit (Puerto 9090)**: Servicio web nativo de AlmaLinux que no instala entorno gráfico pesado en el servidor. Proyecta en el navegador de la laptop una terminal interactiva completa, gestión de almacenamiento, monitor de servicios `systemd` y métricas de rendimiento en tiempo real.
*   **Diagnóstico Físico Inicial (Convertidor Activo VGA a HDMI)**:
    *   Para visualizar el arranque inicial del BIOS (POST) o verificar la configuración de red inicial, se conecta un convertidor activo de VGA macho a HDMI hembra (con alimentación USB a 5V desde el propio chasis del servidor), proyectando la imagen analógica en un monitor externo estándar con entrada HDMI.

---

## 4. Estructura de Memoria del Codebase: Google OKF v0.2 + Karpathy LLM Wiki

Para que el entorno de desarrollo agéntico **Antigravity IDE** mantenga una comprensión profunda del código y tome decisiones consistentes a través de múltiples sesiones de trabajo, el repositorio incorpora una memoria de proyecto basada en la especificación **Google Open Knowledge Format (OKF v0.2)** y el patrón **LLM Wiki**.

### 4.1. Principios de la Base de Conocimiento Compilada

*   **Sustitución de RAG por Compilación**: En lugar de fragmentar documentos en fragmentos vectoriales y reinterpretar el contexto en cada consulta, el conocimiento del proyecto se precompila en páginas Markdown enlazadas con metadatos estructurados en YAML.
*   **Esquema de Tres Capas**:
    1.  `raw/`: Archivos fuente inmutables (especificaciones técnicas del servidor HP, manuales de hardware, límites de cuotas de las nubes gratuitas).
    2.  `wiki/`: Artículos compilados organizados en `concepts/`, `systems/` y `entities/`.
    3.  `index.md` y `log.md`: Archivos de navegación del grafo de conocimiento y bitácora cronológica acumulativa de cambios y decisiones arquitectónicas.
*   **Disciplina de Consulta Obligatoria**: Antes de generar o modificar código, el agente en Antigravity IDE debe consultar `index.md` y la página conceptual relevante, asegurando que se respeten los patrones previamente acordados.

### 4.2. Estructura de Directorios del Repositorio

```text
xeon-nexus-sentinel/
├── .github/
│   └── workflows/
│       └── deploy.yml              # Pipeline de compilación y publicación a GitHub Pages
├── AGENTS.md                       # Reglas operativas y directivas de estilo para Antigravity IDE
├── SPEC.md                         # Especificación técnica del formato OKF v0.2 aplicado al proyecto
├── index.md                        # Índice general y grafo de navegación para el LLM
├── log.md                          # Registro cronológico append-only de decisiones y tareas
├── raw/                            # Documentación inmutable de referencia
│   ├── hardware/
│   │   ├── hp-ml150-g6-specs.md
│   │   └── intel-xeon-lga1366.md
│   └── cloud/
│       └── free-tier-limits.md
├── wiki/                           # Conocimiento compilado bajo estándar OKF
│   ├── systems/
│   │   ├── almalinux-daemon.md
│   │   ├── cloud-relay-api.md
│   │   └── nextjs-dashboard.md
│   ├── concepts/
│   │   ├── cpu-inference-tuning.md
│   │   ├── randomx-cache-isolation.md
│   │   └── static-client-auth.md
│   └── entities/
│       ├── hp-server-node.md
│       └── windows-laptop-node.md
├── server/                         # Agente de telemetría y control para AlmaLinux 9
│   ├── daemon/
│   │   ├── collector.py            # Recolección de CPU, RAM, temperatura, IA y minería
│   │   ├── config.yaml             # Configuración de endpoints y umbrales de alerta
│   │   └── requirements.txt
│   ├── systemd/
│   │   └── xeon-sentinel.service    # Servicio systemd para ejecución en segundo plano
│   └── scripts/
│       ├── numa-tuning.sh          # Optimización de balanceo de memoria NUMA
│       └── ai-miner-governor.sh    # Control de afinidad y alternancia entre IA y minería
├── cloud-relay/                    # Microservicio Python para SaaS gratuito (Koyeb/Zeabur/Render)
│   ├── app/
│   │   ├── main.py                 # Endpoints FastAPI: /telemetry, /auth, /health
│   │   ├── auth.py                 # Validación de credenciales y generación de JWT
│   │   └── store.py                # Almacén de métricas en memoria volátil
│   ├── Dockerfile
│   └── requirements.txt
├── dashboard/                      # Aplicación Next.js (Frontend estático)
│   ├── package.json
│   ├── next.config.mjs             # Configuración output: 'export' y basePath para GitHub Pages
│   ├── tailwind.config.ts
│   ├── src/
│   │   ├── app/
│   │   │   ├── layout.tsx
│   │   │   ├── page.tsx            # Panel principal de telemetría
│   │   │   └── login/
│   │   │       └── page.tsx        # Interfaz de acceso con usuario y contraseña
│   │   ├── components/
│   │   │   ├── ServerMetrics.tsx   # Gráficas de CPU, RAM y temperaturas
│   │   │   ├── AiStatus.tsx        # Rendimiento de IA local (tokens/segundo, TTFT)
│   │   │   ├── MiningStatus.tsx    # Hashrate RandomX e hilos activos
│   │   │   └── AuthGuard.tsx       # Componente de protección de rutas y sesión
│   │   └── lib/
│   │       ├── api.ts              # Cliente de consumo HTTP hacia el Cloud Relay
│   │       └── crypto.ts           # Funciones criptográficas Web Crypto API
│   └── public/
└── README.md
```

---

## 5. Capa de Servicios REST en Python sobre Plataformas SaaS Gratuitas

Dado que el servidor local se encuentra en una red privada residencial y el frontend de GitHub Pages se distribuye como archivos estáticos, se implementa un microservicio intermedio en Python (*Cloud Relay*) sobre plataformas que ofrecen niveles de uso gratuitos permanentes o créditos mensuales renovables.

### Comparativa de Proveedores Gratuitos para Desplegar el Cloud Relay

La siguiente tabla compara las características de los proveedores en la nube analizados para alojar la API REST en Python sin costo:

| Proveedor Cloud | Cuota Gratuita de Cómputo | Política de Inactividad (Sleep) | Requiere Tarjeta | Idoneidad para el Relay |
| :--- | :--- | :--- | :--- | :--- |
| **Koyeb** | MicroVM con 512 MB RAM, 0.1 vCPU, 100 GB egress | Se suspende tras 1 hora sin tráfico | Sí (preautorización temporal) | Muy alta (mantiene la instancia tibia durante periodos activos) |
| **Zeabur** | Crédito de $5 USD mensuales renovables | Suspensión automática al agotar créditos o inactividad | No | Excelente (despliegue ágil sin riesgo de facturación inesperada) |
| **Render** | 512 MB RAM, 750 horas mensuales de cómputo | Se suspende tras 15 minutos de inactividad | No | Buena (requiere tolerar cold start de ~60 segundos tras pausas) |

### Mecánica de Comunicación del Relay

1.  **Ingestión Segura**: El daemon en AlmaLinux realiza peticiones periódicas `POST /api/telemetry` hacia la URL pública del Cloud Relay, protegiendo el payload mediante un token secreto precompartido (`X-Server-Token`).
2.  **Distribución y Control de Acceso**: El Cloud Relay expone el endpoint `GET /api/telemetry/latest`. Para acceder a los datos, el cliente debe presentar un encabezado `Authorization: Bearer <TOKEN>` emitido tras validar con éxito el usuario y la contraseña.
3.  **Gestión de Memoria Volátil**: El Relay mantiene una cola circular en memoria RAM con las últimas 100 muestras de telemetría, eliminando la necesidad de conectar una base de datos externa persistente y evitando cargos por almacenamiento.

---

## 6. Monitoreo Integral del Servidor: Hardware, Inferencia de IA y Criptominería

El daemon de recolección en AlmaLinux (`server/daemon/collector.py`) monitorea de forma coordinada tres áreas críticas de la máquina:

### 6.1. Métricas de Hardware y Sistema Operativo

*   **Uso de Procesador por Núcleo**: Lectura periódica de contadores en `/proc/stat` y frecuencias reales en `/proc/cpuinfo`.
*   **Estados Energéticos (C-States)**: Supervisión con la herramienta de kernel `turbostat` para evaluar el tiempo en estados de ahorro de energía versus estados de alto rendimiento.
*   **Memoria RAM y Topología NUMA**: Lectura de `/proc/meminfo` y monitoreo del balanceo entre canales de memoria mediante `numastat` para detectar accesos cruzados que aumenten la latencia.
*   **Temperaturas**: Consulta de sensores térmicos a través de `lm_sensors` o comandos de bajo nivel IPMI hacia el controlador BMC.

### 6.2. Monitoreo de Procesos de Inferencia de IA Local

*   **Modelos Cuantizados en CPU**: Ejecución de modelos ligeros adaptados a instrucciones vectoriales (como Llama 3.2 1B/3B, Qwen 2.5 0.5B/1.5B o Gemma 2B en formato GGUF con cuantización `Q4_K_M`).
*   **Métricas Evaluadas**:
    *   Velocidad de generación de tokens por segundo (`tok/s`).
    *   Tiempo hasta el primer token (TTFT).
    *   Memoria RAM ocupada por los pesos del modelo y la memoria intermedia de contexto (KV Cache).
*   **Aislamiento de Cómputo**: Restricción de afinidad de CPU mediante `taskset` o directivas `CPUAffinity` en `systemd` para reservar núcleos dedicados a tareas esenciales del sistema.

### 6.3. Monitoreo y Gobernanza de Criptominería (RandomX)

*   **Requisito Estricto de Caché L3**: El algoritmo RandomX exige **2 MB de memoria caché L3 por cada hilo de minería activo**. En procesadores Intel Xeon antiguos, el número de hilos de minería en XMRig debe configurarse de acuerdo con la fórmula matemática:

$$\text{Hilos Máximos} = \left\lfloor \frac{\text{Caché L3 Total en MB}}{2} \right\rfloor$$

Asignar más hilos de los permitidos por la caché física satura el bus de datos y destruye el rendimiento.

*   **Gobernanza de Convivencia con la IA**: La minería y la inferencia de lenguaje compiten severamente por el ancho de banda de la memoria RAM. El script de gobernanza (`ai-miner-governor.sh`) implementa un semáforo de recursos:
    *   Al detectar actividad de inferencia en el motor de IA, envía un comando de pausa al endpoint HTTP local del minero en localhost.
    *   Al terminar la generación de texto, el script reactiva la minería de fondo.
*   **Métricas Registradas**: Hashrate instantáneo (`H/s`), porcentaje de bloques/shares aceptados y temperatura del encapsulado térmico.

---

## 7. Frontend Next.js en GitHub Pages con Autenticación User/Password

El despliegue en GitHub Pages requiere compilar el frontend como un sitio puramente estático (`output: 'export'`), lo que significa que el servidor web de GitHub solo sirve archivos HTML, CSS y JavaScript precargados, sin posibilidad de ejecutar código Node.js dinámico en el servidor.

### Flujo de Autenticación Criptográfica para Sitios Estáticos

Para proteger el panel de control bajo estas condiciones:

1.  **Formulario de Acceso**: La aplicación dirige al usuario a una pantalla de inicio de sesión (`/login`).
2.  **Cifrado en el Navegador**: La contraseña ingresada no viaja en texto plano; el navegador calcula un resumen criptográfico mediante la Web Crypto API (SHA-256 o PBKDF2).
3.  **Validación en el Cloud Relay**: El hash resultante se envía al endpoint `/api/auth/login` del microservicio en Python. El servicio compara el valor contra las credenciales autorizadas configuradas en sus variables de entorno seguras (`ADMIN_USER` y `ADMIN_PASSWORD_HASH`) y genera un token JWT firmado.
4.  **Guardia de Rutas (`AuthGuard`)**: El componente `AuthGuard` verifica la presencia del token en `sessionStorage`. Si el token es válido, permite ver el panel; de lo contrario, intercepta la navegación y redirige al inicio de sesión.
5.  **Solicitudes Protegidas**: Todas las consultas a `/api/telemetry/latest` incluyen el token en el encabezado `Authorization: Bearer <TOKEN>`. Si un usuario intenta acceder directamente sin autenticación, la API rechaza la solicitud con un código HTTP `401 Unauthorized`.

---

## 8. Prompt Maestro para Inicialización en Antigravity IDE

A continuación se presenta el prompt completo, estructurado y listo para ser copiado en **Antigravity IDE** para inicializar el repositorio `merolhack/xeon-nexus-sentinel`:

```text
# INSTRUCCIÓN MAESTRA DE INICIALIZACIÓN: REPOSITORIO XEON-NEXUS-SENTINEL

Actúa como un Principal Systems Architect y Full-Stack Engineer. Tu objetivo es inicializar y construir de forma completa y funcional el repositorio merolhack/xeon-nexus-sentinel.

Este proyecto consiste en una plataforma integral de monitoreo, telemetría y administración para un servidor HP ProLiant (Intel Xeon) en modo headless con AlmaLinux 9 Minimal, integrado con una estación de trabajo Windows 11 (Ollama), microservicios REST en Python sobre infraestructura SaaS gratuita y un frontend estático en Next.js publicado en GitHub Pages con autenticación mediante usuario y contraseña.

---

### FASE 1: MEMORIA DEL CODEBASE (ESTÁNDAR GOOGLE OKF v0.2 + KARPATHY LLM WIKI)

Antes de escribir código funcional, inicializa la estructura de memoria agéntica del proyecto en la raíz del repositorio siguiendo el estándar Google Open Knowledge Format (OKF v0.2) y el patrón LLM Wiki:

1. Crea el archivo AGENTS.md con las reglas de ingeniería, guías de estilo y protocolo de consulta obligatoria para agentes en Antigravity IDE.
2. Crea el archivo SPEC.md documentando la taxonomía del conocimiento y los tipos de documentos (system, concept, entity, spec).
3. Crea el archivo index.md como índice raíz navegable para el modelo con enlaces relativos a cada sección del proyecto.
4. Crea el archivo log.md como bitácora append-only de decisiones técnicas y registro de tareas.
5. Crea el directorio raw/ con las especificaciones del servidor HP ProLiant ML150 G6 (Xeon LGA1366, RAM DDR3 ECC, red Gigabit y BMC iLO 100i).
6. Crea el directorio wiki/ con subdirectorios systems/, concepts/ y entities/. Cada archivo DEBE incluir el encabezado YAML formal de OKF:
   ---
   type: concept
   title: "Nombre del Elemento"
   description: "Descripción concisa para indexación rápida"
   tags: [monitoreo, almalinux, hardware]
   created: 2026-11-22
   updated: 2026-11-22
   ---
7. El agente DEBE consultar index.md y las notas pertinentes de wiki/ antes de ejecutar cualquier cambio de código en sesiones posteriores.

---

### FASE 2: FRONTEND NEXT.JS EN GITHUB PAGES (dashboard/)

* Framework y Tipado: Next.js 14+ con App Router, TypeScript y Tailwind CSS.
* Configuración de Exportación Estática:
  * Configurar next.config.mjs con output: 'export', trailingSlash: true, images: { unoptimized: true } y el basePath: '/xeon-nexus-sentinel'.
* Seguridad y Autenticación:
  * Implementar pantalla de inicio de sesión en /src/app/login/page.tsx con campos de usuario y contraseña.
  * Crear el componente AuthGuard.tsx que proteja las rutas privadas y almacene el token JWT de sesión en sessionStorage.
  * Diseñar la utilidad criptográfica en /src/lib/crypto.ts utilizando la Web Crypto API nativa.
* Paneles de Control (Dashboard):
  * Server Node: Visualización de uso de CPU por núcleo, memoria RAM, temperaturas y frecuencias de reloj.
  * AI Workloads: Estado del motor de inferencia local (Ollama en Windows 11 o llama.cpp en AlmaLinux), modelo activo, velocidad en tokens por segundo (tok/s) y latencia TTFT.
  * Mining Node: Hashrate instantáneo de RandomX (H/s), conteo de hilos activos (respetando la regla de 2 MB de caché L3 por hilo) y estado del semáforo de alternancia entre IA y minería.
  * Network & Management: Estado del enlace local Ethernet/WiFi, acceso web a Cockpit (puerto 9090) y telemetría del controlador HP iLO 100i.

---

### FASE 3: CLOUD RELAY API EN PYTHON PARA SAAS GRATUITO (cloud-relay/)

* Framework: Python 3.12 con FastAPI, Uvicorn y Pydantic.
* Optimización para PaaS Gratuito (Koyeb / Zeabur / Render):
  * Consumo mínimo de memoria (<100 MB RAM) y soporte tolerante a ciclos de inactividad (cold starts).
* Endpoints Requeridos:
  * POST /api/telemetry: Endpoint de ingestión protegido por encabezado X-Server-Token que recibe los datos desde el servidor AlmaLinux.
  * GET /api/telemetry/latest: Entrega las métricas más recientes al frontend Next.js (protegido por token Bearer).
  * POST /api/auth/login: Valida usuario y contraseña contra variables de entorno seguras (ADMIN_USER, ADMIN_PASSWORD_HASH) y emite un token JWT con tiempo de expiración.
  * GET /api/health: Comprobación de estado para servicios externos de monitoreo de disponibilidad.
* Archivos Requeridos: app/main.py, app/auth.py, app/store.py, Dockerfile y requirements.txt.

---

### FASE 4: AGENTE DE TELEMETRÍA Y GOBERNANZA EN ALMALINUX 9 (server/)

* Lenguaje: Python 3 sin entorno gráfico ni librerías pesadas.
* Módulos y Scripts:
  * collector.py: Recopila periódicamente el uso de CPU y memoria desde /proc/stat y /proc/meminfo, ejecuta consultas a numastat y turbostat, e interroga la API local del minero XMRig y Ollama/llama.cpp en localhost. Empaqueta los datos en formato JSON y los envía mediante POST al Cloud Relay.
  * ai-miner-governor.sh: Script de control que monitorea la actividad del proceso de IA; al detectar inferencia activa, suspende la minería en XMRig para liberar el bus de memoria, y la reanuda cuando la inferencia concluye.
  * xeon-sentinel.service: Unidad de servicio para systemd que garantiza la ejecución continua del daemon en segundo plano y su reinicio ante fallos.

---

### FASE 5: INTEGRACIÓN Y AUTOMATIZACIÓN CI/CD (.github/workflows/deploy.yml)

* Configura un pipeline de GitHub Actions que al recibir cambios en la rama main:
  1. Instale las dependencias de Node.js y ejecute npm run build.
  2. Extraiga los artefactos estáticos generados en dashboard/out/.
  3. Publique de forma automática el contenido en la rama gh-pages para habilitar el sitio web público en GitHub Pages.

---

### FASE 6: DOCUMENTACIÓN DEL REPOSITORIO (README.md)

* Genera un archivo README.md exhaustivo y profesional que explique:
  1. La arquitectura general del sistema y el flujo de telemetría.
  2. Guía paso a paso para la configuración headless del servidor HP ProLiant (conexión con cable de red, acceso por SSH con llaves ED25519, administración mediante Cockpit en el puerto 9090 y uso del convertidor activo VGA a HDMI para diagnóstico).
  3. Instrucciones de despliegue del Cloud Relay en Koyeb, Zeabur o Render.
  4. Configuración de credenciales de acceso y variables de entorno para GitHub Pages y el Cloud Relay.

Genera la estructura de directorios, los archivos de memoria OKF y todo el código modular, tipado y completamente funcional.
```


================================================================================
# FILE: wiki/raw/mystnodes-deployment.md
================================================================================

---
type: system
title: "Despliegue de Nodos MystNodes en Windows 11 y AlmaLinux 9"
description: "Guía operativa para instalar, vincular mediante API Key y verificar nodos de ancho de banda Mysterium Network (MystNodes) en estación de trabajo Windows 11 (nativo) y servidor headless AlmaLinux 9 (Docker)"
tags: [mystnodes, mysterium, depin, windows11, almalinux9, docker, hp-proliant, okf]
created: 2026-12-01
updated: 2026-12-01
status: stable
stale_after: 2027-06-01
sources:
  - resource: https://my.mystnodes.com/setup-node
    title: MystNodes Node Operator Portal
  - resource: https://help.mystnodes.com/en/articles/8006125-node-ui-management
    title: MystNodes Node UI Management Guide
  - resource: https://help.mystnodes.com/en/collections/2590936-tequilapi-and-cli-mystnodes-help-center
    title: Mysterium CLI & TequilAPI Documentation
---

# Despliegue de Nodos MystNodes en Windows 11 y AlmaLinux 9

## 1. Resumen Arquitectónico y Estrategia Multi-ISP

Para maximizar el rendimiento de red sin degradar los recursos de cómputo ni duplicar direcciones IP residenciales, el despliegue se divide según la naturaleza de cada nodo físico:

| Nodo Físico | Sistema Operativo | Método de Despliegue | Puerto Local (Node UI) | Justificación Técnica |
| :--- | :--- | :--- | :--- | :--- |
| **Laptop THUNDEROBOT ZERO** (`laptop-node`) | Windows 11 Pro | Instalador nativo (`MystNodes Launcher`) | `http://localhost:4449` | Evita la sobrecarga de RAM y el doble NAT de WSL2/Docker Desktop; mejora el *NAT traversal* sobre la IP residencial primaria. |
| **Servidor HP ProLiant ML150 G6** (`hp-server-node`) | AlmaLinux 9 (Headless) | Contenedor Docker (`mysteriumnetwork/myst:latest`) | `http://192.168.137.50:4449` | Aísla los túneles WireGuard del sistema operativo anfitrión, no requiere entorno gráfico y garantiza persistencia de identidad (`keystore`). |

---

## 2. Requisitos Previos y Obtención de API Key

Antes de instalar en cualquiera de los dos equipos, obtén tu identificador de operador desde el portal web:

1. Accede a `https://my.mystnodes.com/me` (menú inferior izquierdo → perfil de usuario → **Settings**).
2. En el panel **API Key**, haz clic en el ícono de copiar situado junto al botón **Reveal**.
3. *(Opcional para cobros)* En el apartado **Wallet Address**, registra una dirección compatible con la red **Polygon** (los pagos automáticos se liquidan a partir de `5 MYST`).

> ⚠️ **Seguridad:** Nunca almacenes tu API Key ni el contenido del directorio `.mysterium/keystore` dentro del repositorio Git.

---

## 3. Instalación en Windows 11 Pro (Instalador Nativo)

Aplicable a [Nodo de Trabajo: Laptop THUNDEROBOT ZERO](/wiki/entities/thunderobot-laptop-node.md).

### 3.1. Descarga e Instalación
1. Ingresa a `https://my.mystnodes.com/setup-node` y selecciona la tarjeta **Windows** (`Download + guide`).
2. Ejecuta el instalador oficial (`MystNodes Launcher`, editor *NetSys Inc.*, origen `release-assets.githubusercontent.com`) con la opción **Iniciar cuando esté listo** marcada.
3. Permite el acceso en el Firewall de Windows cuando el sistema lo solicite para habilitar el tráfico UDP/WireGuard.

### 3.2. Vinculación (Clickboarding) y Verificación
1. El asistente abrirá automáticamente el navegador en `https://my.mystnodes.com/clickboarding` mostrando tu correo (`merolhack@gmail.com`) y la dirección de identidad generada (`0x...`).
2. Haz clic en **Confirm** para vincular el nodo mediante el protocolo `mystnode://clickboarding/` sin necesidad de ingresar manualmente la API Key.
3. **Verificación:** Al pulsar **Open MystNodes** en la pantalla final (*3 of 3 - MystNode setup complete*), la aplicación de escritorio debe mostrar el indicador verde **Online** y el inicio automático queda gestionado en *Windows Settings > Apps > Startup*.

---

## 4. Instalación en AlmaLinux 9 Headless (Docker)

Aplicable a [Nodo Físico: Servidor HP ProLiant ML150 G6](/wiki/entities/hp-server-node.md) y compatible con [Topología de Red Autónoma: Repetidor AC1200 y Multi-ISP](/wiki/systems/dual-wan-and-repeater-network-topology.md).

### 4.1. Preparación del Motor Docker y Persistencia
Conéctate por SSH al servidor (`192.168.137.50`) con una cuenta con privilegios `sudo` y ejecuta:

```bash
# 1. Instalar Docker Engine si aún no está presente en AlmaLinux 9
sudo dnf config-manager --add-repo [https://download.docker.com/linux/centos/docker-ce.repo](https://download.docker.com/linux/centos/docker-ce.repo)
sudo dnf install -y docker-ce docker-ce-cli containerd.io
sudo systemctl enable --now docker

# 2. Crear directorio persistente para identidad criptográfica (keystore)
mkdir -p ~/.mysterium

# 3. Descargar la imagen oficial más reciente (v1.36.0+ recomendada por seguridad)
sudo docker pull mysteriumnetwork/myst:latest


================================================================================
# FILE: wiki/raw/cloud/free-tier-limits.md
================================================================================

# Restricciones y Cuotas Inmutables de Plataformas SaaS Gratuitas

## 1. GitHub Pages
- **Tipo de Hosting:** Distribución estática pura (HTML, JS, CSS, Media).
- **Límite de Ancho de Banda:** 100 GB por mes.
- **Tamaño Máximo del Repositorio:** 1 GB recomendado.
- **Límite de Compilación (Build):** 10 minutos por ejecución.
- **Requisito Clave:** Para aplicaciones Next.js se requiere compilación estática (`output: 'export'`) y `images: { unoptimized: true }`.

## 2. Koyeb (Nivel Free Eco)
- **Instancia:** MicroVM con 512 MB de RAM y 0.1 vCPU compartida.
- **Tráfico:** 100 GB mensuales de transferencia de salida (egress).
- **Inactividad:** Se suspende automáticamente tras 60 minutos sin recibir tráfico HTTP.
- **Arranque en Frío:** Reactivación rápida en ~3 a 5 segundos.

## 3. Zeabur (Crédito Gratuito)
- **Crédito:** $5 USD mensuales sin vencimiento con renovación periódica.
- **Consumo:** Cobro por segundo de CPU y memoria RAM.
- **Inactividad:** Posibilidad de configurar suspensión ante bajo uso.
- **Ventaja:** Despliegue directo desde repositorio GitHub y sin requerimiento de tarjeta de crédito.

## 4. Render (Nivel Free Web Service)
- **Instancia:** 512 MB RAM compartida y 0.1 vCPU.
- **Tiempo de Cómputo:** 750 horas por mes (suficiente para un servicio 24/7 continuo).
- **Inactividad:** Entra en suspensión (*sleep*) tras 15 minutos sin tráfico entrante.
- **Arranque en Frío (Cold Start):** Demora entre 50 y 90 segundos al recibir la primera petición tras suspensión.


================================================================================
# FILE: wiki/raw/hardware/hp-ml150-g6-specs.md
================================================================================

# Ficha Técnica Inmutable: Servidor HP ProLiant ML150 G6

## Especificaciones del Sistema

* **Modelo:** HP ProLiant ML150 G6 (Torre / Bastidor 5U)
* **Arquitectura de Procesador:** Dual Socket Intel LGA1366
* **Chipset:** Intel 5520 / 5500
* **Controlador de Gestión Remota:** HP Integrated Lights-Out 100i (iLO 100i BMC)
  * Protocolos: IPMI 2.0, Virtual KVM, Interfaz Web dedicada, Puerto Fast Ethernet 10/100 RJ-45
* **Memoria Soportada:**
  * Ranuras: 12 ranuras DIMM (6 por procesador)
  * Tipo: DDR3 Registered (RDIMM) o Unbuffered (UDIMM) ECC
  * Canales: 3 canales de memoria por zócalo (Triple-Channel)
  * Frecuencias: 800 / 1066 / 1333 MHz
* **Almacenamiento:**
  * Controlador SATA/SAS HP Smart Array B110i o P410
  * Bahías: Hasta 4 bahías LFF (3.5 pulgadas) Non-Hot Plug o Hot Plug
* **Interfaces de Red:**
  * Controladora integrada HP NC107i Gigabit Server Adapter (10/100/1000 Mbps)
* **Salida de Vídeo:**
  * Chipset gráfico integrado Matrox G200e (32 MB SDRAM) con puerto analógico VGA DB-15 trasero.
* **Alimentación Eléctrica:**
  * Fuente de poder estándar 460W Non-Hot Plug / 750W Hot Plug (eficiencia 80 PLUS).


================================================================================
# FILE: wiki/raw/hardware/intel-xeon-lga1366.md
================================================================================

# Ficha Técnica Inmutable: Arquitectura Intel Xeon LGA1366 (Nehalem / Westmere)

## Características del Microprocesador

* **Zócalo:** LGA 1366 (Socket B)
* **Familias Comunes:**
  * Nehalem-EP (45nm): Xeon 5500 Series (ej. E5520, X5570) - 4 núcleos / 8 hilos
  * Westmere-EP (32nm): Xeon 5600 Series (ej. E5620, X5650, X5675) - 4 o 6 núcleos / 8 o 12 hilos
* **Conjunto de Instrucciones:**
  * x86-64, MMX, SSE, SSE2, SSE3, SSSE3, SSE4.1, SSE4.2
  * **NOTA CRÍTICA:** No soporta instrucciones AVX, AVX2 ni AVX-512. La inferencia de modelos de lenguaje debe compilarse específicamente para SSE4.2 en `llama.cpp`.
* **Topología de Caché:**
  * L1: 32 KB datos + 32 KB instrucciones por núcleo
  * L2: 256 KB dedicados por núcleo
  * L3 (Smart Cache Compartida): 8 MB (Nehalem 4 núcleos) o 12 MB (Westmere 6 núcleos)
* **Interconexión QuickPath Interconnect (QPI):**
  * Enlaces punto a punto entre procesadores y chipset a 4.8 GT/s, 5.86 GT/s o 6.4 GT/s.
* **Controlador de Memoria Integrado (IMC) y NUMA:**
  * Arquitectura Non-Uniform Memory Access (NUMA).
  * Cada procesador posee acceso directo a sus bancos de memoria local de triple canal. El acceso a la memoria del segundo socket atraviesa el bus QPI, incrementando la latencia en ~30-40%.


================================================================================
# FILE: wiki/raw/runbook-operacion-remota-p0-p2-nextjs-ia.md
================================================================================

---
type: raw-historical
title: "Runbook Operativo P0–P2: Prompts Remotos desde Next.js hacia Ollama, LiteLLM, NVIDIA NIM, Groq y dsh"
status: historical
archived_at: 2026-12-20
superseded_by:
  - wiki/guides/remote-operations-p0-p2-checklist.md
  - wiki/concepts/dsh-litellm-troubleshooting-and-quirks.md
---

> **Estado:** Documento **histórico** (conservado sin borrado como registro de revisiones previas). El conocimiento vigente y aplicable a `xeon-nexus-sentinel` fue ingerido de forma modular en [remote-operations-p0-p2-checklist.md](../guides/remote-operations-p0-p2-checklist.md) y [dsh-litellm-troubleshooting-and-quirks.md](../concepts/dsh-litellm-troubleshooting-and-quirks.md). Las fases P0–P1 y las pruebas `BDD-1`..`BDD-9` ya fueron ejecutadas el `2026-12-20` (ver `wiki/log.md`).

# Runbook Operativo P0–P2: Prompts Remotos desde Next.js hacia Ollama, LiteLLM, NVIDIA NIM, Groq y `dsh`

> **Objetivo:** Operar y validar de extremo a extremo la plataforma **Xeon-Nexus-Sentinel** para enviar prompts desde el aplicativo **Next.js** (desplegado en GitHub Pages / Render) hacia **Ollama**, **LiteLLM (`:4000`)**, **NVIDIA NIM**, **Groq Cloud**, **Cohere** y **DeepSeek Harness (`dsh`)**, permitiendo desarrollar sitios web y aplicaciones móviles a distancia desde Chrome Desktop o Android por **Tailscale Serve** (`tailnet only`).

---

## 0. Arquitectura de Control y Estado Base Verificado

### Separación Zero Trust en 3 Planos
1. **Plano 1 — Observabilidad Pública (Next.js + Render Cloud Relay + Supabase Postgres 17):** Muestra telemetría agregada, consumo IA (`llm_usage_hourly`), historial de ejecuciones (`agent_runs`) e ingresos pasivos (`container_traffic_daily`, `myst_node_daily`). **Nunca** transporta prompts, código ni credenciales.
2. **Plano 2 — Control Privado (`Tailscale Serve` `*.ts.net` → WSL2):**
   - `https://<tu-nodo>.<tailnet>.ts.net` → `127.0.0.1:8765` (`ollama-agent`, Python `3.12.8`, bridges `dsh` + `codebase-memory-mcp` + `services_ctl`).
   - `https://<tu-nodo>.<tailnet>.ts.net:8443` → `127.0.0.1:3080` (`dsh web`).
3. **Plano 3 — Inferencia Unificada (Windows 11 nativo):** `LiteLLM Proxy (:4000)` + `Ollama (:11434)` alcanzables desde WSL2 vía `127.0.0.1` (`networkingMode=mirrored`).

### Pre-chequeo rápido del host antes de iniciar P0
Ejecuta en **WSL2** (`~/fl/xeon-nexus-sentinel`) y en **PowerShell** (Windows 11):

```bash
# En WSL2: comprobar servicios locales de inferencia y agente
curl -s -o /dev/null -w "ollama-agent :8765 -> HTTP %{http_code}\n" 127.0.0.1:8765/api/models
curl -s -o /dev/null -w "LiteLLM      :4000 -> HTTP %{http_code}\n" 127.0.0.1:4000/health/liveliness
curl -s -o /dev/null -w "Ollama       :11434 -> HTTP %{http_code}\n" 127.0.0.1:11434/api/version
```

```powershell
# En PowerShell (desde ruta local en disco, nunca UNC): confirmar Tailscale Serve activo sin Exit Node
tailscale status
tailscale serve status
```

*Resultado esperado:* `ollama-agent` responde `401` (auth activa), `LiteLLM` y `Ollama` responden `200`, `tailscale serve status` muestra `:443` → `127.0.0.1:8765` y `:8443` → `127.0.0.1:3080` (`tailnet only`, sin Funnel).

---

## 1. Fase P0 — Publicación, Producción en Render y Arranque de `dsh web`

### P0.1 Auditoría, Commit y Despliegue del Frontend Next.js (GitHub Pages / Actions)
Antes de subir los cambios de las Fases 1A, 1B y 2 (`OllamaConsole.tsx`, `AgentRunsPanel.tsx`, `ServicesControlPanel.tsx`, `ollama.ts`, `services_ctl.py`, `dsh_runner.py`), ejecuta las validaciones limpias en **WSL2**:

```bash
cd ~/fl/xeon-nexus-sentinel

# 1. Higiene de archivos NTFS Zone.Identifier y escaneo de secretos
python3 scripts/clean_ntfs_zones.py
bash scripts/scan-secrets.sh repo

# 2. Tests unitarios de ollama-agent (34/34 esperados)
./ollama-agent/.venv/bin/python -m unittest discover -s ollama-agent/tests -v

# 3. Verificación de tipos y build estático de Next.js
cd dashboard
npx tsc --noEmit
npm run build
cd ..

# 4. Revisar estado Git (verificar que no haya archivos privados ni respaldos temporales)
git status
```

Una vez confirmado `0` secretos y `git status` limpio, realiza el commit y push:

```bash
git add dashboard/ ollama-agent/ wiki/ scripts/
git commit -m "feat(control-plane): litellm aliases, dsh job cancelation y services allowlist"
git push origin main
```

**Validación P0.1:**
- Verifica en GitHub Actions que los workflows **`Deploy Next.js Dashboard to GitHub Pages`** y **`CI Ollama Agent`** terminen en `success`.

---

### P0.2 Producción en Render (`cloud-relay`) y Telemetría de Contenedores
Asegura que el Cloud Relay en Render esté actualizado con el último código de `main` y que `telemetry-watcher` reporte a producción en lugar de solo al relay local:

1. Verifica la salud de Render Cloud Relay (puede tardar ~60 s si estaba suspendido en plan Free) consultando `/api/health`.
2. Revisa `passive-income/.env` (sin imprimir credenciales en consola) y confirma que `METRICS_API_URL` apunte a la URL HTTPS de producción en Render (`/api/metrics`).
3. Reinicia únicamente `telemetry-watcher` dentro de `passive-income/` usando `docker compose up -d --no-deps telemetry-watcher` y revisa sus últimos logs (`docker compose logs --tail=20 telemetry-watcher`).

**Validación P0.2:**
- Los logs de `telemetry-watcher` deben mostrar envíos con `[OK 200]` hacia Render.
- `GET /api/ai/summary` y `GET /api/agents/runs` en el Cloud Relay sin cabecera de autorización deben responder `HTTP 401` (protección JWT activa).

---

### P0.3 Iniciar `dsh web` con URL Pública de Tailscale (`:8443`)
Para operar **DeepSeek Harness** de forma interactiva desde el navegador (Desktop o Android) a través del puerto `:8443` publicado por Tailscale Serve:

```bash
# En WSL2 (reemplaza <tu-nodo>.<tailnet>.ts.net por el hostname exacto de `tailscale serve status`)
dsh --profile web-0.3-test --no-open \
  --public-url "https://<tu-nodo>.<tailnet>.ts.net:8443" \
  --trusted-host "<tu-nodo>.<tailnet>.ts.net:8443"
```

*(Alternativa: si ya configuraste el perfil en `services_ctl.py`, puedes iniciar `dsh-web` desde el panel `ServicesControlPanel.tsx` o `POST /api/services/dsh-web/start` una vez validados los flags).*

**Validación P0.3:**
- Comprueba desde WSL2 o Windows que `:3080` responde localmente y que `https://<tu-nodo>.<tailnet>.ts.net:8443` carga el pairing de `dsh web` sin error de *trusted host*.
- Guarda en `AgentRunsPanel.tsx` únicamente la URL base limpia `https://<tu-nodo>.<tailnet>.ts.net:8443` (**sin** parámetros de autenticación en la URL ni en `localStorage`).

---

## 2. Fase P1 — Validación End-to-End (Web, Móvil Android e Ingresos Pasivos)

### P1.1 Validación de Endpoints por `curl` (Loopback y Tailscale HTTPS)
En **WSL2**, carga el token desde `.env` en memoria (sin imprimirlo) y valida los endpoints de `ollama-agent` tanto en loopback como a través de la URL privada de Tailscale:

```bash
cd ~/fl/xeon-nexus-sentinel
set -a && source .env && set +a

# 1. Catálogo unificado (Ollama + LiteLLM + Groq + NVIDIA NIM)
curl -s -w "\nHTTP %{http_code}\n" \
  -H "Authorization: Bearer $OLLAMA_AGENT_TOKEN" \
  https://<tu-nodo>.<tailnet>.ts.net/api/models

# 2. Control de servicios allowlisted (Fase 2)
curl -s -w "\nHTTP %{http_code}\n" \
  -H "Authorization: Bearer $OLLAMA_AGENT_TOKEN" \
  https://<tu-nodo>.<tailnet>.ts.net/api/services

# 3. Bridge Codebase Memory (proyectos indexados en WSL2)
curl -s -w "\nHTTP %{http_code}\n" \
  -H "Authorization: Bearer $OLLAMA_AGENT_TOKEN" \
  https://<tu-nodo>.<tailnet>.ts.net/api/cbm/projects

# 4. Historial de runs y jobs dsh
curl -s -w "\nHTTP %{http_code}\n" \
  -H "Authorization: Bearer $OLLAMA_AGENT_TOKEN" \
  https://<tu-nodo>.<tailnet>.ts.net/api/agents/runs
```

*Nota:* Si `ollama-agent` necesitara reiniciarse en WSL2, hazlo con `env -u OLLAMA_AGENT_TOKEN bash scripts/start-ollama-agent.sh` para evitar heredar tokens antiguos en memoria de la shell.

---

### P1.2 Prueba de Envío de Prompts a Distancia (Ollama, LiteLLM, NVIDIA NIM, Groq)
Abre el aplicativo **Next.js** en **Chrome Desktop** (y luego en **Chrome Android** con Tailscale encendido):

1. **Conexión del perfil local:**
   - En el panel de conexión de `OllamaConsole.tsx`, introduce `https://<tu-nodo>.<tailnet>.ts.net` y tu `OLLAMA_AGENT_TOKEN`.
   - Pulsa **Conectar** y **Guardar perfil** (en Android verifica que `localStorage` persista tras recargar la pestaña y descarta el aviso de Google Password Manager si aparece).
2. **Prueba por proveedor / alias (desarrollo web y móvil):**
   - **`Ollama local` (`qwen3:8b-8k`):** Selecciona un proyecto en WSL2 (ej. `xeon-nexus-sentinel` o `dqro.mx`), adjunta un archivo acotado con rango `#L1-L40` y solicita una revisión rápida de seguridad o configuración.
   - **`LiteLLM Proxy` (`litellm:nemotron-lightning-nvidia` o `litellm:kimi-k3-pro-nvidia`):** Cambia al `<optgroup>` de LiteLLM y pide un `propose_diff` sobre un componente Next.js o archivo de app móvil (ej. ajuste de layout responsivo o hook).
   - **`Groq` (`groq:openai/gpt-oss-120b` o `litellm:groq-gpt-oss-120b`):** Ejecuta un prompt de generación de boilerplate / pruebas unitarias.
   - **`auto:orchestrate`:** Envía una tarea indicando `task_category` y `stack` (`nodejs`, `python` o `wordpress`) y verifica el streaming SSE (`meta`, `token`, `done`) sin errores de CORS.

**Criterio de aceptación P1.2:**
- `DASHBOARD_ORIGINS` en `.env` contiene el origen exacto de tu frontend (`https://merolhack.github.io` y/o la URL de Render si aplica; nunca `*`).
- Ninguna petición de `POST /api/chat` ni el texto del prompt viajan hacia Render o Supabase.

---

### P1.3 Prueba de Flujo Autónomo `dsh headless` (`AgentRunsPanel.tsx`)
1. En `AgentRunsPanel.tsx`, abre la sección **Lanzar job dsh**.
2. Selecciona un repositorio permitido en `DSH_ALLOWED_REPOS` (ej. `xeon-nexus-sentinel`), escribe un *brief* acotado (ej. añadir o verificar un comentario/test inocuo en una rama o reporte), con `max_tasks = 1`.
3. Envía el formulario (`POST /api/agents/jobs`, debe devolver `202 Accepted`) y confirma el refresco de estado (`queued` → `running`).
4. Prueba el botón **Cancelar activo** (`DELETE /api/agents/jobs/{job_id}`) en un job de prueba para validar la señal `SIGTERM` y la transición a estado `cancelled`.

*(Alternativa equivalente por `curl` desde WSL2 para validar `202` y `DELETE`):*
```bash
JOB_JSON=$(curl -s -X POST \
  -H "Authorization: Bearer $OLLAMA_AGENT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"repo":"xeon-nexus-sentinel","brief":"Verificar estado del repositorio sin modificar archivos productivos","max_tasks":1}' \
  https://<tu-nodo>.<tailnet>.ts.net/api/agents/jobs)
echo "$JOB_JSON"
```

---

### P1.4 Prueba de Control de Servicios y Vista Móvil (`ServicesControlPanel.tsx`)
1. En `ServicesControlPanel.tsx` (Desktop y **Chrome Android** en viewport `390×844`), valida la carga de `GET /api/services` (`packetstream`, `earnapp`, `telemetry-watcher`, `dsh-web`, `ai-sync`).
2. Ejecuta una acción segura como **`ai-sync`** (disparar sincronización bajo demanda) y comprueba la actualización de estado en pantalla sin errores en DevTools Console.

---

### P1.5 Verificación de Ingresos Pasivos (`TrafficPanel.tsx` + MystNodes)
1. En **WSL2 / PowerShell**, confirma que los tres servicios siguen activos **sin Exit Node** en Tailscale:
   ```bash
   docker ps --format "table {{.Names}}\t{{.Status}}" | grep -E "packetstream|earnapp|telemetry-watcher"
   ```
   Y abre en Windows `http://localhost:4449` para confirmar que **MystNodes** sigue en estado **Online** (si pasó brevemente a *Pending* al activar Tailscale, espera 1–3 minutos a que reconecte WireGuard).
2. En el dashboard Next.js (`TrafficPanel.tsx`), verifica que `GET /api/snapshot` y `GET /api/metrics/history?days=7` muestren `packetstream`, `earnapp` (`running` + tráfico RX/TX) y los datos de `myst_node_daily` sin exponer direcciones de billetera ni credenciales.

---

## 3. Fase P2 — Integración Futura del Servidor HP ProLiant (`AlmaLinux 9`)

Una vez consolidada la operación remota en Windows 11 + WSL2, integra el servidor físico **HP ProLiant ML150 G6** como nodo remoto seguro en tu misma tailnet:

### P2.1 Copia y Auditoría del Script en AlmaLinux 9
Desde **PowerShell** en Windows 11, copia el script de administración remota al servidor físico:

```powershell
scp .\server\scripts\setup-remote-admin-almalinux.sh <usuario-almalinux>@<IP-LAN-HP-PROLIANT>:/tmp/setup-remote-admin-almalinux.sh
```

Conéctate por SSH al HP ProLiant y ejecuta primero la auditoría en modo solo lectura:

```bash
sudo bash /tmp/setup-remote-admin-almalinux.sh --check-only
```

### P2.2 Activación de Tailscale, SSH y Cockpit (`:9090`)
Obtén la IP de Tailscale (`100.x.x.x`) de tu teléfono Android desde `tailscale status` y aplica el endurecimiento en el servidor físico:

```bash
sudo bash /tmp/setup-remote-admin-almalinux.sh \
  --apply \
  --phone-ip 100.x.x.x
```

**Validación P2.2:**
- Confirma que el servidor aparece en `tailscale status`.
- Desde Android (conectado por datos móviles 4G/5G con Tailscale activo), valida acceso SSH (clave ED25519) y acceso HTTPS a **Cockpit** en `https://<ip-tailscale-hp>:9090`.

### P2.3 Segundo Perfil de Agente (Opcional, Sin Privilegios)
- Si deseas ejecutar inferencia CPU (`llama.cpp`) o tareas remotas en el HP ProLiant desde el selector del Dashboard Next.js, despliega una segunda instancia de `ollama-agent` bajo un **usuario sin privilegios** (nunca reutilices `collector.py`, que corre como `root`).

---

## 4. Riesgos Operativos y Reglas de Higiene Continuas

| Riesgo / Punto de Atención | Mitigación Obligatoria |
| :--- | :--- |
| **Token expuesto o desincronizado** | Si el `OLLAMA_AGENT_TOKEN` actual se usó en pruebas iniciales, rótalo en `.env`, `%LOCALAPPDATA%\Xeon-Nexus-Sentinel\ollama-agent.token` y en el perfil guardado en Chrome Android; reinicia con `env -u OLLAMA_AGENT_TOKEN bash scripts/start-ollama-agent.sh`. |
| **Rate limits (`429`) en nube gratuita** | Mantén la concurrencia de `dsh_runner.py` en **1 worker secuencial** (~40 RPM compartidos en NVIDIA NIM) y vigila el cuello de **8K TPM en Groq**. |
| **Cold start en Render Free** | El primer `GET /api/health` tras 15 min de inactividad puede tardar ~60 s; los clientes web y `run_ai_sync.sh` deben tolerarlo sin reintentos agresivos. |
| **Contadores RX/TX y `docker.sock`** | `telemetry-watcher` usa `docker.sock:ro` (solo lectura) y calcula deltas diarios en `watcher-state/state.json`; no recrees `packetstream`/`earnapp` innecesariamente para no reiniciar contadores. |
| **Tráfico residencial de ingresos pasivos** | Mantén **Exit Node desactivado** en Tailscale para que MystNodes, PacketStream y EarnApp sigan operando con tu IP residencial directa. |


================================================================================
# FILE: wiki/raw/prompt-maestro-orquestacion-nextjs-dsh-litellm.md
================================================================================

# Prompt Maestro para Antigravity IDE: Plataforma Unificada Next.js + DeepSeek Harness (`dsh`) + LiteLLM

> **Propósito:** Prompt operativo robusto para ejecutar en **Antigravity IDE** sobre Windows 11 Pro + WSL2 (`Ubuntu-20.04`). Permite consolidar, operar y evolucionar el ecosistema completo para despachar prompts desde la aplicación **Next.js** hacia **DeepSeek Harness (`dsh`)** o **LiteLLM (`:4000`)** de forma segura (Zero Trust), cubriendo desarrollo web, desarrollo móvil, administración de infraestructura cloud e ingresos pasivos.

---

## Prompt listo para copiar y ejecutar en Antigravity IDE

```markdown
Actúa como un Principal Systems Architect, DevOps & Full-Stack AI Engineer operando en Windows 11 Pro + WSL2 (`Ubuntu-20.04`). Tu misión es auditar, completar, validar y operar la plataforma unificada de control remoto de agentes e infraestructura **Xeon-Nexus-Sentinel**, permitiendo enviar prompts desde la aplicación **Next.js** hacia **DeepSeek Harness (`dsh`)** o directamente hacia **LiteLLM (`:4000`)** para trabajar en proyectos de **desarrollo web**, **desarrollo móvil**, **administración cloud** e **ingresos pasivos**.

---

### 1. REGLAS INMUTABLES DE SEGURIDAD, CUOTA Y ENTORNO

1. **Arquitectura Zero Trust en 3 Planos (No negociable):**
   - **Plano 1 — Observabilidad Pública (Next.js en GitHub Pages / Render + Cloud Relay FastAPI en Render + Supabase Postgres 17):** Solo recibe y muestra telemetría agregada, métricas de uso IA (`llm_usage_hourly`), historial de ejecuciones (`agent_runs`) y estado de ingresos pasivos (`container_traffic_daily`, `myst_node_daily`). **PROHIBIDO** enviar prompts, código fuente, respuestas ni credenciales de proveedores o base de datos a través de Render, Supabase o el bundle estático de Next.js.
   - **Plano 2 — Control Privado (`Tailscale Serve` `*.ts.net` → `ollama-agent :8765` en WSL2 y `dsh web :3080` en `:8443`):** Todo envío de prompts, propuestas de diff, consultas a Codebase Memory y disparo de trabajos `dsh` ocurre exclusivamente por HTTPS privado de Tailscale con autenticación de nodo y *allowlist* cerrada (`DSH_ALLOWED_REPOS`). **PROHIBIDO** abrir puertos locales en el router, habilitar Tailscale Funnel o ejecutar shell libre.
   - **Plano 3 — Inferencia Unificada (Windows nativo):** `LiteLLM Proxy (:4000)` + `Ollama (:11434)` corren en Windows 11 y son alcanzados desde WSL2 vía `127.0.0.1` (`networkingMode=mirrored`).
2. **Higiene de Datos Sensibles y Gatekeeper:**
   - **NUNCA** leas, imprimas, registres en logs ni subas a Git archivos de configuración privada, certificados, llaves ni direcciones de billetera.
   - Toda tarea que involucre información sensible o modo offline debe enrutarse obligatoriamente a **Ollama local** (`qwen3:8b-agent` / `qwen3:8b-8k`, `num_ctx: 8192`, `think: false`).
3. **Ahorro de Tokens en Antigravity IDE:**
   - Antes de leer archivos completos, consulta **`index.md` + `wiki/`** y usa **`codebase-memory-mcp`** (`search_graph`, `get_code_snippet`, `get_architecture`) o **`agy-fast`** (`quick_outline`, `read_slices`, `apply_edits`, `run_checks`).
   - No dupliques facturación delegando generación extensa a MCPs externos si puedes ejecutarla en el flujo principal; reserva **NVIDIA NIM** y **Groq Cloud** para el enrutamiento vía **LiteLLM**.
   - Mantén **concurrencia = 1** en trabajos `dsh` / `NVIDIA NIM` (~40 RPM compartidos) y aplica `enable_thinking: false` en modelos Nemotron.
4. **Higiene Windows / WSL / Disco:**
   - Limpia archivos residuales `*Zone.Identifier*` (`python3 scripts/clean_ntfs_zones.py`) antes de probar o hacer commit.
   - No ejecutes `docker:prune` global ni scripts de despliegue productivo sin confirmación explícita (`deploy:ionos`).

---

### 2. INVENTARIO DEL STACK A COORDINAR

| Capa | Tecnologías y Ubicación |
| :--- | :--- |
| **Frontend Web / Móvil** | **Next.js** (`dashboard/`, `output: 'export'`, GitHub Pages y/o hosting en **Render**), Tailwind CSS, TypeScript, **Chrome** Desktop/Android (PWA / vista móvil responsiva; proyectos web Next.js/WordPress `dqro.mx` y apps móviles Expo/Capacitor). |
| **Backend Cloud & BD** | **Render** (`cloud-relay` en **Python 3.12** FastAPI + Uvicorn, <100 MB RAM) y **Supabase** (Postgres 17 con RLS `service_role only`: `container_traffic_daily`, `server_telemetry_hourly`, `myst_node_daily`, `llm_usage_hourly`, `agent_runs`). |
| **Plano de Control Local (WSL2)** | **`ollama-agent`** (`:8765`, venv **Python 3.11+** en **WSL2**, `scripts/start-ollama-agent.sh`), **`dsh`** (`@deepseek-ai/dsh`, perfiles `headless`, `web`, `web-0.3-test` en `:3080`, `~/.dsh/scripts/orchestrate-feature.py`, `dsh_runner.py`), **`codebase-memory-mcp`** (grafo local + UI `:9749` opcional + endpoints read-only `/api/cbm/*`). |
| **Inferencia Unificada (Windows)** | **LiteLLM Proxy** (`:4000`, `custom_callbacks.py`, `logs/llm_calls.jsonl`, trazas OpenTelemetry en **Jaeger** `:16686`), **Ollama** (`:11434`, RTX 4060 8 GB VRAM), **NVIDIA NIM** (`kimi-k3-pro`, `nemotron-vl`, `nemotron-3.5-lightning`), **Groq Cloud** (`groq/gpt-oss-120b`, `qwen/qwen3.6-27b`, cuidando límite 8K TPM) y **Cohere** (`command-a-plus`). |
| **Automatización OS y Contenedores** | **PowerShell** (`scripts/start-ollama-agent.ps1`, `scripts/setup-tailscale-serve-ai.ps1`, `scripts/windows/start-litellm.ps1`), **Servicios Windows / Task Scheduler** (`LiteLLM-Proxy`, `Ollama-Serve`, `Docker Desktop`, `Tailscale`), **Docker Desktop** (contenedores en WSL2). |
| **Ingresos Pasivos e Infraestructura** | Stack **`passive-income/`** en Docker (`packetstream`, `earnapp`, `telemetry-watcher`), **MystNodes** (`mysteriumnetwork/myst:latest` / TequilAPI `:4050` o nodo nativo), servidor físico **HP ProLiant ML150 G6** (AlmaLinux 9 headless, SSH ED25519, Cockpit `:9090`), y arquitectura **Base (`x402`)** si aplica. |
| **Calidad y Verificación** | **Node.js** (`npm run build`, `node --test`, `tsc --noEmit`), **Python** (`pytest` / `unittest`), **Navegador Chrome** + **Playwright** (**E2E**) y escenarios `Given-When-Then` (**BDD**). |

---

### 3. PLAN DE EJECUCIÓN POR FASES

#### Fase 0: Diagnóstico de Entorno (Windows 11 + WSL2 + Servicios)
1. Desde **PowerShell** (en ruta local de Windows, nunca UNC) y **WSL2**, verifica sin imprimir credenciales:
   - Estado de **Servicios Windows / Task Scheduler**: `LiteLLM-Proxy` (`127.0.0.1:4000/health/liveliness`), `Ollama-Serve` (`127.0.0.1:11434/api/tags`), `Tailscale` (`Running` y rutas `Tailscale Serve` hacia `:8765` y `:8443 → :3080`) y `Docker Desktop`.
   - Estado en **WSL2**: venv Python 3.11+ para `ollama-agent`, proceso `dsh` (`:3080`), binario `codebase-memory-mcp`, `cron.service` (`run_ai_sync.sh`) y contenedores Docker (`docker ps`: `packetstream`, `earnapp`, `telemetry-watcher`, etc.).
   - Estado en **Cloud**: `GET /api/health` en Render Cloud Relay y conectividad con Supabase.
2. Ejecuta `python3 scripts/clean_ntfs_zones.py` e indexa/actualiza el grafo en `codebase-memory-mcp`.

#### Fase 1: Conexión Unificada Next.js → `ollama-agent` → LiteLLM y DeepSeek Harness (`dsh`)
Implementa o valida en el código (sin exponer credenciales):
1. **Enrutamiento de Prompts hacia LiteLLM (`OllamaConsole.tsx` + `ollama-agent`):**
   - Asegura que `ollama-agent` en WSL2 (`scripts/start-ollama-agent.sh`) consuma el proxy LiteLLM local (`:4000/v1`) como backend único (`litellm:<alias>` con *fail-closed* a Ollama local ante contenido sensible).
   - Añade o valida en `OllamaConsole.tsx` el selector explícito de alias (`ollama` local, `nemotron-lightning-nvidia`, `kimi-k3-pro-nvidia`, `groq` `gpt-oss-120b`, `cohere`) y el selector de proyecto WSL (`/home/merolhack/fl/*`) con lectura acotada (`#L<inicio>-L<fin>`) y consulta previa al bridge read-only `/api/cbm/*` de **Codebase Memory**.
2. **Despacho de Prompts hacia DeepSeek Harness (`dsh`) (`AgentRunsPanel.tsx` + `dsh_runner.py`):**
   - **Canal interactivo:** Publicar `dsh --profile web-0.3-test --no-open` con `--public-url` y `--trusted-host` apuntando al dominio privado Tailscale Serve (`:8443`), vinculando esa URL base limpia en `AgentRunsPanel.tsx`.
   - **Canal desatendido (*headless*):** Formulario controlado en `AgentRunsPanel.tsx` conectado a `POST /api/agents/jobs` (`{ repo, brief, max_tasks, profile }`) y cancelación (`DELETE /api/agents/jobs/{id}`), ejecutado por `dsh_runner.py` (1 worker secuencial, allowlist `DSH_ALLOWED_REPOS`, timeout 900 s, sin `git push` automático).
3. **Observabilidad IA en Render + Supabase:**
   - Verifica `scripts/ai_usage_collector.py` (`llm_calls.jsonl` → `POST /api/ai/usage` → `llm_usage_hourly`) y `scripts/sync_dsh_runs.py` (`~/.dsh/orchestrator-reports/*.jsonl` → `POST /api/agents/runs` → `agent_runs`), asegurando su renderizado en `AiUsagePanel.tsx` y `AgentRunsPanel.tsx`.

#### Fase 2: Flujos Especializados por Dominio (Web, Móvil, Cloud e Ingresos Pasivos)
Prepara perfiles/plantillas o endpoints *allowlisted* para operar los 4 casos de uso desde Next.js / `dsh`:
1. **Desarrollo Web (Next.js y WordPress/PHP):**
   - Next.js: build estático (`npm run build`), validación de tipos (`tsc --noEmit`) y previsualización local.
   - WordPress (`dqro.mx` u otros): pruebas rápidas con `wp-playground-mcp` (WASM) o jobs asíncronos acotados para `test:local` en Docker Desktop (`docker compose up -d --wait` y `docker compose down --remove-orphans` al terminar).
2. **Desarrollo Móvil (Android / PWA / Expo o Capacitor):**
   - Verificación responsiva en viewport móvil (390×844) en **Navegador Chrome**, persistencia de `localStorage` y manejo de reconexión ante pausas de red celular o *cold starts* de Render Free.
3. **Administración de Infraestructura Cloud y Servicios Windows:**
   - Panel *allowlisted* (`ServicesControlPanel.tsx` + `/api/services/{name}/{start|stop|restart}` en `ollama-agent`) limitado estrictamente a servicios seguros (`dsh-web`, contenedores de `passive-income`, `cbm-ui`, `run_ai_sync.sh`, y gestión de tareas `Ollama-Serve` / `LiteLLM-Proxy` vía PowerShell en Windows; **nunca** detener `ollama-agent` ni `Tailscale`).
   - Supervisión de **Render** (estado de servicio y *cold start*), **Supabase** (migraciones y 0 warnings en Security Advisor) y enlace futuro con **HP ProLiant AlmaLinux 9** (SSH/Cockpit vía Tailscale).
4. **Ingresos Pasivos (`passive-income/` + `MystNodes`):**
   - Monitoreo en vivo desde Docker (`packetstream`, `earnapp`, `telemetry-watcher`) y TequilAPI `:4050` (`mystnodes`), reflejado en `TrafficPanel.tsx` vía `GET /api/snapshot` y persistido en Supabase (`container_traffic_daily`, `myst_node_daily`) sin exponer direcciones ni credenciales.

#### Fase 3: Pruebas Automatizadas (Unitarias, BDD y E2E en Chrome)
1. **Pruebas Unitarias y de Contrato:**
   - Python (`ollama-agent` y `cloud-relay`): ejecuta `pytest` / `unittest` cubriendo enrutamiento LiteLLM, Gatekeeper de privacidad, bridge `/api/cbm/*`, cola `dsh_runner.py` (409 Conflict si ocupado, 403 si repo no autorizado) y `ai_usage_collector.py`.
   - Node.js / TypeScript (`dashboard/`): ejecuta `tsc --noEmit`, `npm run build` y `node --test`.
2. **Pruebas BDD (`Given-When-Then`):**
   - Valida escenarios BDD para:
     - *Escenario 1 (Prompt vía LiteLLM):* Dado un usuario autenticado en Tailscale, cuando envía un prompt no sensible desde Next.js, entonces `ollama-agent` lo enruta por `:4000/v1` y registra el consumo agregado sin guardar el texto del prompt en Supabase.
     - *Escenario 2 (Prompt vía DeepSeek Harness):* Dado un repo en `DSH_ALLOWED_REPOS`, cuando se lanza un job `dsh` desde `AgentRunsPanel`, entonces se encola secuencialmente (máx. 1 activo) y publica el resultado en `agent_runs`.
     - *Escenario 3 (Gatekeeper de privacidad):* Dado un prompt o archivo con datos sensibles, entonces el acceso se bloquea o fuerza exclusivamente a `ollama-local`.
     - *Escenario 4 (Ingresos pasivos):* Dado un cambio de estado en Docker (`packetstream`/`earnapp`/`mystnodes`), entonces `telemetry-watcher` lo reporta en ≤30 s al Cloud Relay y se refleja en `TrafficPanel`.
3. **Pruebas E2E con Navegador Chrome (Playwright):**
   - Verifica en **Chrome** (headless y viewport móvil Android) el flujo completo del dashboard Next.js: login JWT, carga de `/api/snapshot`, paneles `AiUsagePanel` y `AgentRunsPanel`, envío de prompt de prueba hacia `ollama-agent` (con mock o servicio vivo) y verificación de consola sin errores ni fugas en `localStorage`/red.
4. **Limpieza post-test:** Si levantaste contenedores Docker para pruebas, detén únicamente los contenedores temporales de prueba (`docker compose down --remove-orphans`) sin afectar los contenedores activos de `passive-income` si están operando en producción local.

#### Fase 4: Auditoría Final, Documentación Viva y GitHub
1. Ejecuta escaneo de secretos (`scripts/scan-secrets.sh repo` o equivalente) exigiendo **`0` exposiciones**.
2. Elimina cualquier archivo `*Zone.Identifier*`.
3. Actualiza `wiki/`, `index.md` y `log.md` (formato Google OKF v0.2) con los cambios realizados y los resultados reales de las pruebas (Unit/BDD/E2E).
4. Re-indexa `codebase-memory-mcp` (`index_repository`).
5. Presenta al usuario el resumen de cambios, la salida de las pruebas y **solicita confirmación explícita** antes de ejecutar `git commit` y `git push` hacia GitHub (y de verificar el pipeline de GitHub Actions / despliegue en Render y GitHub Pages).
```


================================================================================
# FILE: wiki/raw/dsh-litellm-ollama-lessons-learned.md
================================================================================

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


================================================================================
# FILE: wiki/raw/common-operations.md
================================================================================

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


================================================================================
# FILE: wiki/log.md (HISTORIAL Y BITÁCORA RECIENTE)
================================================================================

   - **Decisión:** ganancias = **solo tráfico** (sin colector de saldos; saldos en los paneles oficiales).
   - **Cambios:** `watcher.py` calcula `rx_today`/`tx_today` por deltas (maneja recreación de contenedor y cambio de día, estado en `passive-income/watcher-state/`); `TrafficPanel.tsx` muestra "Hoy" y total. Prueba local: segundo ciclo `rx_today` 1538 / 4013 bytes; test unitario de deltas OK.
   - **Despliegue:** commit `11a3de0` en `main` (autoDeploy Render + GitHub Pages). Pendiente manual: definir `METRICS_API_TOKEN` en Render, copiarlo a `passive-income/.env` y apuntar `METRICS_API_URL` a producción; el sondeo de `/api/metrics` agotó timeout (relay free dormido o desplegando).

- [2026-12-19] Persistencia de agregados en Supabase (`xeon-nexus-sentinel` / `rjnjdkkwsoxhgievxnjn`):
   - **Autor / Agente:** Antigravity IDE (vía Supabase MCP)
   - **Migraciones:** `supabase/migrations/20261219160600_init_telemetry_aggregates.sql` (`container_traffic_daily`, `server_telemetry_hourly`, RLS + `service_role` only) y `20261219160643_revoke_rls_auto_enable_public_exec.sql` (`0 WARN` en Security Advisor).
   - **Backend & Frontend:** `cloud-relay/app/supabase_client.py` (REST stdlib, throttling 300 s, soporte `sb_secret_...` solo vía `apikey` y legacy JWT), endpoints `GET /api/metrics/history` y `GET /api/telemetry/hourly`, tabla de 7 días en `TrafficPanel.tsx`, variables en `render.yaml` y `.env.example`.
   - **Pendiente manual:** agregar `SUPABASE_URL` y `SUPABASE_SECRET_KEY` en Render (Environment), desplegar (commit/push) y verificar filas reales en Supabase.

- [2026-12-19] Optimización multi-nodo A+B+C e integración MystNodes (TequilAPI):
   - **Autor / Agente:** Antigravity IDE
   - **Cambios:** `TelemetryStore` multi-nodo + hidratación desde Supabase + `GET /api/snapshot` + `GZip` + `Cache-Control` en Cloud Relay (`main.py`, `store.py`, `supabase_client.py`); migración `20261219163332_add_myst_node_daily.sql` (RLS `service_role`); `watcher.py` con TequilAPI `4050` (header `Host: 127.0.0.1:4050`, sin exponer `0x`), chequeo `30 s`, POST `120 s` o cambio de estado; `server/daemon/config.yaml` `interval_seconds: 30`; dashboard con 1 solo polling `/api/snapshot` cada `20 s` pausado en `document.hidden`, badge `ONLINE/OFFLINE` real y tarjeta MystNodes.
   - **Validación:** `py_compile`, tests unitarios (`test_abc.py`, `test_supabase_client.py`), `tsc --noEmit` y lectura en vivo desde `telemetry-watcher` (`0.27 s`, `15.118373 MYST` total, `3.959455` reclamable, `5/5` servicios, 0 direcciones `0x`).

- [2026-12-19] Ingesta modular de evolución de telemetría e interoperabilidad con `dsh`:
   - **Autor / Agente:** Antigravity IDE
   - **Cambios:** creada `wiki/synthesis/telemetry-evolution-and-external-consumers.md` (comparativa antes/después, línea base `904b60e`, hitos de métricas y contrato API/seguridad para DeepSeek harness); actualizados `wiki/systems/almalinux-daemon.md`, `wiki/systems/nextjs-dashboard.md`, `wiki/synthesis/README.md` e `index.md`.

- [2026-12-19] Ingesta modular de DeepSeek Harness (`dsh@0.3.0-rc.4`) y `dsh-orchestrator`:
   - **Autor / Agente:** Antigravity IDE
   - **Cambios:** creados `wiki/systems/deepseek-harness-dsh.md` (instalación Node `v24.24.0`, advertencia `allowScripts` de npm 11, respaldo/clonación `web` → `web-0.3-test`, composición Cordis, `sandbox-policy` global y deriva del catálogo LiteLLM con `cohere-command-a-plus`), `wiki/systems/dsh-orchestrator-plugin.md` (`@aiwayds/dsh-orchestrator@1.8.1`, loop planner-executor-review, persistencia dual y riesgos operativos) y `wiki/concepts/dsh-remote-connection-and-security.md` (diagnóstico de la advertencia loopback `127.0.0.1:3080`, rechazo de wildcards `--host`, pairing y opciones Tailscale/HTTPS). Actualizados `index.md` y `log.md`.
   - **Seguridad:** todos los tokens de sesión (`?token=<REDACTED>`) y claves API (`apiKeyEnv`) fueron omitidos/redactados; cero secretos en VCS.

- [2026-12-19] Ingesta modular de `agent-orchestration-bench`, `~/.dsh/scripts/` y arquitectura unificada Next.js:
   - **Autor / Agente:** Antigravity IDE
   - **Cambios:** creados `wiki/systems/agent-orchestration-bench.md` (LiteLLM nativo Windows vs Docker, `custom_callbacks.py`, puente `:4001`, 6 alias y límites reales, Codebase Memory `0.9.0`, `num_ctx 8192` `100% GPU` y resultados `n=10`), `wiki/systems/dsh-local-scripts-and-automation.md` (auditoría de `start-dsh-clean.sh` y discrepancias vs runbook, `orchestrate-feature.py`, `migrate_dsh_llm_pi_ai.py`, perfiles `headless`/`web`/`web-0.3-test`) y `wiki/concepts/unified-remote-ai-agent-stack.md` (mapa de estado actual, arquitectura Zero Trust en 3 planos y roadmap P0–P3 para conectar Next.js con `dsh`, Codebase Memory, LiteLLM, Supabase, Render, NVIDIA NIM, Groq y Ollama). Actualizados `index.md` y `log.md`.
   - **Seguridad:** inspección realizada con redacción automática de claves/tokens; cero secretos escritos en la wiki.

- [2026-12-19] Implementación integral P0 → P3 + ingesta modular en LLM Wiki:
   - **Autor / Agente:** Antigravity IDE
   - **P0 (Base segura):** endurecido `~/.dsh/scripts/start-dsh-clean.sh` (respaldo `.bak`, `DSH_PROFILE`, `curl --max-time 5`, `CLEAN_ZONES`, `CHECK_REPO`, `bash -n` OK) y versionado en `scripts/start-dsh-clean.sh`; actualizado `wiki/systems/dsh-local-scripts-and-automation.md`.
   - **P1 (Observabilidad IA):** migración `supabase/migrations/20261219173500_add_llm_usage_hourly.sql`, `AiUsageStore`, `POST /api/ai/usage` + `GET /api/ai/summary` en Cloud Relay, `scripts/ai_usage_collector.py` (probado en vivo: `70` cubetas horarias reales, detectando `8/8` timeouts `~6,000,160 ms` en `kimi-k3-pro-nvidia`) y `dashboard/src/components/AiUsagePanel.tsx`; documentado en `wiki/systems/ai-usage-observability-pipeline.md`.
   - **P2 (LiteLLM + CBM bridge):** `ollama-agent/app/cbm.py`, soporte `litellm:<alias>` (loopback HTTP + fail-closed a Ollama) y endpoints read-only `/api/cbm/*`; documentado en `wiki/systems/ollama-agent-litellm-cbm-bridge.md`.
   - **P3 (Control remoto `dsh`):** migración `supabase/migrations/20261219174000_add_agent_runs.sql`, `AgentRunsStore`, `POST/GET /api/agents/runs` en Cloud Relay, `ollama-agent/app/dsh_runner.py` (1 worker, allowlist `DSH_ALLOWED_REPOS`), `scripts/sync_dsh_runs.py` (`--dry-run` OK: `1` run) y `dashboard/src/components/AgentRunsPanel.tsx`; documentado en `wiki/systems/dsh-remote-control-plane.md`.
   - **Validaciones:** `py_compile` OK, `ollama-agent` `29/29` unit tests OK (`0.806 s`), `next build` OK (`5/5` rutas estáticas, `/` `19.6 kB`).

- [2026-12-19] Despliegue en producción (GitHub + Render + Supabase) y carga inicial P1/P3:
   - **GitHub / Render / CI:** commit `c8fb393` en `main`; `Deploy Next.js Dashboard to GitHub Pages` (`50519223235`, `1m2s` `success`), `CI Ollama Agent` (`50519223209`, `12s` `success`), Render auto-deploy verificado (`GET /api/ai/summary` y `GET /api/agents/runs` → `401` sin JWT).
   - **Supabase (`rjnjdkkwsoxhgievxnjn`):** aplicadas vía MCP `20261219174808_add_llm_usage_hourly` y `20261219174809_add_agent_runs` (5 migraciones totales, Security Advisor `0 WARN / 0 ERROR`). Nota: `.github/workflows/` no incluye auto-migración de Supabase.
   - **Carga inicial verificada:** `ai_usage_collector.py` → `70` cubetas (`3,554` reqs, `28` HTTP `429`) en `public.llm_usage_hourly`; `sync_dsh_runs.py` → `1` run (`20261218-081231-t1`) en `public.agent_runs`.

- [2026-12-19] Operación continua local (cron WSL + launchers `ollama-agent` + helper Tailscale Serve):
   - **Sincronización periódica:** creado `scripts/run_ai_sync.sh` (`flock`, rotación `2 MiB`, `timeout 30s`, lectura segura de `passive-income/.env` sin exponer valores) e instalado en crontab WSL `*/5 * * * *` (`cron.service` activo). Ejecución manual OK (`21` cubetas `48h` + `1` run `dsh`, `HTTP 200`).
   - **Launchers `ollama-agent`:** creados `scripts/start-ollama-agent.ps1` (`-CheckOnly` OK, `LITELLM_BASE_URL=http://127.0.0.1:4000/v1`, `DSH_ALLOWED_REPOS=xeon-nexus-sentinel,agent-orchestration-bench`) y `scripts/start-ollama-agent.sh` (`bash -n` OK; requiere venv Python 3.11+ en WSL para `cbm.py` y `dsh_runner.py`).
   - **Tailscale Serve:** creado `scripts/setup-tailscale-serve-ai.ps1` (puertos `443` → `8765`, `8443` → `3080`). Tailscale detectado en estado `Stopped`; sin FQDN/IPs sensibles versionadas en VCS.

- [2026-12-19] Ingesta modular de control remoto de servicios y vías de envío de prompts (`Next.js + Tailscale`):
   - **Cambios:** creado `wiki/concepts/remote-service-lifecycle-and-prompt-dispatch.md` (línea base verificada: `LiteLLM-Proxy` `Running`, `Ollama` `200`, `dsh web-0.3-test` `401`, Docker `packetstream`/`earnapp`/`telemetry-watcher` activos, Tailscale `Stopped`; matriz de servicios controlables vs no controlables, recomendación de `ollama-agent` en WSL2 Python `3.11+`, comparativa de las 3 vías para enviar prompts a `dsh`/`LiteLLM` y checklist de 4 pasos para la siguiente sesión). Actualizados `index.md` y `log.md`.


- [2026-12-19] Reorganización de LLM Wiki (`index.md` y `log.md` movidos a `wiki/`):
   - **Cambios:** movidos `index.md` → `wiki/index.md` y `log.md` → `wiki/log.md` con `git mv` preservando historial. Actualizados los enlaces internos en `wiki/index.md` a rutas relativas válidas (eliminando prefijos `file:///`), las referencias en `AGENTS.md`, `README.md`, `SPEC.md`, `wiki/synthesis/weekly-telemetry-audit-2026-w49.md`, `wiki/systems/gemini-notebook-authentication.md`, `wiki/systems/passive-income-bandwidth-sharing.md`, `wiki/systems/remote-prompt-dispatch.md` y `wiki/systems/remote-workspace-jobs-and-docker-testing.md`, y las rutas de lectura en `scripts/sync-wiki-to-notebook.mjs`, `scripts/compile-bundle.mjs` y `scripts/export-bundle.mjs`.
   - **Revisión de `raw/`:** confirmado que `raw/` SÍ es parte de la LLM Wiki (capa inmutable de fuentes según `SPEC.md`, `README.md` y los scripts de compilación/sincronización). Se detectó además una carpeta paralela `wiki/raw/` con 3 documentos adicionales (sin mover, pendiente de decisión del usuario).
- [2026-12-19] Consolidación de `raw/` → `wiki/raw/`:
   - **Cambios:** movidos `raw/cloud/` → `wiki/raw/cloud/` y `raw/hardware/` → `wiki/raw/hardware/` con `git mv` y eliminada la carpeta vacía `raw/`. Actualizadas referencias en `AGENTS.md`, `README.md`, `SPEC.md`, `wiki/index.md` y scripts (`sync-wiki-to-notebook.mjs`, `compile-bundle.mjs`, `export-bundle.mjs`).

- [2026-12-19] Fase 1A — Soporte `litellm:<alias>` en Next.js (`OllamaConsole.tsx` + `ollama.ts`):
   - **Cambios:** `dashboard/src/lib/ollama.ts` (`litellm_enabled` y `providers.litellm` en `OllamaOrchestrationInfo`) y `dashboard/src/components/OllamaConsole.tsx` (`modelLabel` para `litellm:` y `<optgroup label="LiteLLM Proxy (:4000) · Multi-proveedor">`).
   - **Estado local verificado (`127.0.0.1`):** `LiteLLM :4000` (`200`), `Ollama :11434` (`200`), `ollama-agent :8765` activo en WSL2 con `.venv` Python `3.12.8` (`401` sin token en `/api/models`), `codebase-memory` UI (`:9749`), Docker `passive-income` (`packetstream`/`earnapp`/`telemetry-watcher`), Render `/api/health` (`200`).
   - **Wiki modular actualizada:** `wiki/systems/ollama-agent-litellm-cbm-bridge.md`.

- [2026-12-19] Fase 1B — Cancelación y formulario de jobs `dsh headless`:
   - **Backend `ollama-agent`:** añadido `cancel_job()` con seguimiento de `proc` (`SIGTERM`) y estado `cancelled` en `ollama-agent/app/dsh_runner.py`; expuesto `DELETE /api/agents/jobs/{job_id}` (`404`/`409`) y habilitado `DELETE` en `CORSMiddleware` en `ollama-agent/app/main.py`.
   - **Frontend Next.js:** añadidos `fetchDshJobs`, `launchDshJob` y `cancelDshJob` en `dashboard/src/lib/ollama.ts`, y sección desplegable **Lanzar job dsh** + botón **Cancelar activo** en `dashboard/src/components/AgentRunsPanel.tsx` (reutiliza perfil activo, incluido `http://127.0.0.1:8765`).
   - **Wiki modular actualizada:** `wiki/systems/dsh-remote-control-plane.md`.

- [2026-12-19] Fase 2 — Control de servicios locales allowlisted:
   - **Backend `ollama-agent`:** creado `ollama-agent/app/services_ctl.py` (allowlist cerrada: `packetstream`, `earnapp`, `telemetry-watcher`, `dsh-web`, `ai-sync`; sin `shell=True`, timeouts `5–25 s`, PID file `dsh-web.pid`). Expuestos `GET /api/services` y `POST /api/services/{service_name}/{action}` en `ollama-agent/app/main.py`.
   - **Frontend Next.js:** añadidos `fetchLocalServices` y `runLocalServiceAction` en `dashboard/src/lib/ollama.ts`, creado `dashboard/src/components/ServicesControlPanel.tsx` y montado en `dashboard/src/app/page.tsx`.
   - **Wiki modular creada:** `wiki/systems/local-services-control-panel.md` (registrada en `wiki/index.md`).

- [2026-12-19] Fase 3 — Pruebas integrales, escaneo de secretos y re-indexación:
   - **Unit tests `ollama-agent`:** añadido `ollama-agent/tests/test_phase1b_phase2.py`; ejecutado `unittest discover` → **`34/34` OK** (`0.704 s`).
   - **Frontend Next.js (`dashboard/`):** `npx tsc --noEmit` (`0` errores) y `npm run build` OK (`5/5` rutas estáticas, `/` `21.9 kB`, First Load JS `109 kB`).
   - **Seguridad e higiene:** `clean_ntfs_zones.py` (`0` archivos), `scripts/scan-secrets.sh repo` (`0` credenciales expuestas).
   - **Codebase Memory:** re-indexado `home-merolhack-fl-xeon-nexus-sentinel` (`2,624` nodos, `4,781` aristas, `status: indexed`).
   - **Pendiente final (diferido por usuario):** activar Tailscale Serve (`scripts/setup-tailscale-serve-ai.ps1 -Apply` + `tailscale serve status`), reiniciar el proceso vivo de `ollama-agent` (`:8765`) para cargar los nuevos endpoints, sincronizar Gemini Notebook si se desea y confirmar `git commit`/`git push`.

- [2026-12-20] Activación de Tailscale Serve, reinicio de `ollama-agent` y limpieza de `.venv.bak-py38/`:
   - **Tailscale Serve (`tailnet only`, sin Funnel):** aplicado `scripts/setup-tailscale-serve-ai.ps1 -Apply`: `https://<tu-nodo>.<tailnet>.ts.net` → `http://127.0.0.1:8765` (`ollama-agent`) y `https://<tu-nodo>.<tailnet>.ts.net:8443` → `http://127.0.0.1:3080` (`dsh web`). Sin FQDN ni IPs privadas versionadas en VCS.
   - **`ollama-agent` reiniciado en WSL2:** levantado vía `scripts/start-ollama-agent.sh` (`.venv` Python `3.12.8`, `LITELLM_BASE_URL=http://127.0.0.1:4000/v1`, `DSH_ALLOWED_REPOS=xeon-nexus-sentinel,agent-orchestration-bench`). Verificado `HTTP 401` (auth activa) en `127.0.0.1:8765/api/models`, `127.0.0.1:8765/api/services` y `https://<tu-nodo>.<tailnet>.ts.net/api/services`.
   - **Limpieza:** eliminado el respaldo obsoleto `ollama-agent/.venv.bak-py38/`.

- [2026-12-20] Ejecución del runbook P0–P2 y pruebas BDD/E2E en vivo:
   - **Bug crítico corregido en `scripts/start-ollama-agent.sh`:** `IFS='=' read -r raw_k raw_v` recortaba el `=` final de relleno base64 en `OLLAMA_AGENT_TOKEN` (`44` → `43` caracteres), causando `HTTP 401` incluso con token válido. Reemplazado por `${line%%=*}` / `${line#*=}` y reiniciado `ollama-agent` (PID `2905244`).
   - **Resultados BDD/E2E reales (`127.0.0.1` + Tailscale Serve + Render):**
     - `BDD-1` Auth `401` (Tailscale HTTPS y loopback): **PASS**.
     - `BDD-2` Catálogo `/api/models`: **PASS** (`HTTP 200`, `366 ms`, `ollama=2`, `litellm=6`, `auto=True`).
     - `BDD-3` Bridge `/api/cbm/projects`: **PASS** (`HTTP 200`, `713 ms`, `result.projects` = **`20`** proyectos indexados).
     - `BDD-4` Servicios allowlisted `/api/services`: **PASS** (`packetstream`/`earnapp`/`telemetry-watcher` `running`, `dsh-web` `stopped`, `ai-sync` `ready`; `POST /api/services/ollama-agent/stop` → `403`).
     - `BDD-5` Allowlist `dsh` (`POST /api/agents/jobs` repo prohibido): **PASS** (`403`).
     - `BDD-6` / `BDD-7` Ollama local (`qwen3:8b-agent` / `qwen3:8b-8k`): timeout inicial por carga fría en VRAM; **PASS en caliente** tras verificar `/api/ps` (`qwen3:8b-8k`, `6.18 GB` VRAM en RTX 4060):
       - `BDD-6` Privacy Gatekeeper (`sk-` sintético → Ollama local): **PASS** (`HTTP 200`, `423 ms`, `provider=ollama`, `model=qwen3:8b-agent`, `reason=True`).
       - `BDD-7` Prompt real Ollama local: **PASS** (`HTTP 200`, `83 ms`, `model=qwen3:8b-8k`, `done=True`, `reply='OK'`).
     - `BDD-8` Prompt real vía **LiteLLM** (`litellm:nemotron-lightning-nvidia`): **PASS** (`HTTP 200`, `1,242 ms` en caliente / `9,238 ms` frío, `done=True`, `reply='OK'`).
     - `BDD-9` Render Cloud Relay JWT (`401` en `/api/ai/summary` y `/api/agents/runs`): **PASS** (`/api/health` `200`, `supabase_enabled: true`).
   - **Ingresos pasivos (`telemetry-watcher`):** `[OK 200]` continuo (`packetstream`, `earnapp` y `myst=running`, Tailscale sin Exit Node).
   - **Pendientes del runbook:** levantar `dsh web` en `:8443` y **Fase P2** (HP ProLiant AlmaLinux 9).

- [2026-12-20] Ingesta modular de carga fría en VRAM (Ollama RTX 4060) y sincronización con Gemini Notebook:
   - **Wiki modular creada:** `wiki/concepts/ollama-vram-cold-load-timeouts.md` (registrada en `wiki/index.md`) documentando el timeout inicial `>25–30 s` vs `91–398 ms` en caliente (`qwen3:8b-8k`, `6.18 GB` VRAM en RTX 4060 `8 GB`), comandos de diagnóstico (`/api/ps`, `nvidia-smi`) y mitigaciones (`warmup`, `OLLAMA_TIMEOUT.read`, `OLLAMA_KEEP_ALIVE`).
   - **Commit previo verificado:** `17e1c66` (`main`, `9/9 BDD/E2E PASS`, `0` secretos, `0` archivos `Zone.Identifier`).

- [2026-12-20] Revisión, marcado histórico e ingesta modular de `wiki/raw/` + limpieza `/tmp/xeon-bdd-serve`:
   - **Documentos raw marcados como `status: historical` (sin borrado):** `wiki/raw/runbook-operacion-remota-p0-p2-nextjs-ia.md` y `wiki/raw/dsh-litellm-ollama-lessons-learned.md`, enlazados en `wiki/index.md`.
   - **Wiki modular creada:**
     - `wiki/concepts/dsh-litellm-troubleshooting-and-quirks.md` — matriz de errores/soluciones de DSH `0.3.0-rc.4`, LiteLLM Windows, Groq, Cohere, NIM, Codebase Memory y Docker/WSL2, endpoints de media y exclusiones explícitas frente a `AGENTS.md` (`MAX_NON_OFFLINE_PROMPT_BYTES=8192` no adoptado; `clean_ntfs_zones.py` prevalece sobre `find -delete`).
     - `wiki/guides/remote-operations-p0-p2-checklist.md` — planos Zero Trust, arranque rápido tras reinicio (`--profile web-0.3-test` sin `web` vs `dsh web` default), contratos verificados (`POST/DELETE /api/agents/jobs` con `{"job": ...}`, 6 alias `litellm:*`, 5 servicios allowlisted), Fase P2 HP ProLiant y riesgos continuos.
   - **Limpieza temporal en WSL:** eliminado `/tmp/xeon-bdd-serve`.

- [2026-12-20] Ingesta de `common-operations.md`, auditoría multi-repo (`cadensa-web`/`freelancemexico`/`dqro.mx`) y benchmark `dsh-orchestrator`:
   - **Documento raw marcado `status: historical`:** `wiki/raw/common-operations.md` (sin borrado).
   - **Wiki modular creada:** `wiki/guides/common-operations-prompts-and-executors.md` (registrada en `wiki/index.md`).
   - **Compatibilidad CBM / `dsh`:** los 5 repos (`cadensa-web`, `freelancemexico`, `dqro.mx`, `xeon-nexus-sentinel`, `agent-orchestration-bench`) están indexados en `codebase-memory`. Hallazgos clave: `DSH_ALLOWED_REPOS` por defecto solo permite `xeon-nexus-sentinel,agent-orchestration-bench`; `~/.dsh/cordis.patch.yml` fija globalmente `workspaceRoot: /home/merolhack/fl/dqro.mx`; `freelancemexico` tiene `AGENTS.md` de `35.4 KB` y `7` archivos `dirty` (riesgo watcher loop y desborde 8K).
   - **Benchmark vivo `dsh-orchestrator` vía LiteLLM (`:4000`):** `nemotron-super-vl-nvidia` (`6.41 s`, `valid_json=True`) y `qwen3-agent-no-think` (`12.65 s` frío, `valid_json=True`) superaron a `cohere-command-a-plus` (`valid_json=False`, `1,852` chars) y `kimi-k3-pro-nvidia` (`ReadTimeout` `30 s`). `nemotron-lightning-nvidia` agotó `max_tokens=1024` en `reasoning_content` (`chars=0`), confirmando la necesidad de `maxTokens >= 4096` (`16384` en `web-0.3-test`).
   - **Logs revisados:** `dsh` (`20261218-081231.jsonl`, `t1` `ok` `220.5 s`), LiteLLM (`logs/llm_calls.jsonl` con `HTTP 429` reales en ráfagas rápidas a NIM) y Ollama (`/api/ps` frío, `0.40.25`).
   - **Cambio aplicado en `~/.dsh/profiles/web-0.3-test/cordis.patch.yml`:** `planner.model` cambiado de `cohere-command-a-plus` a `nemotron-super-vl-nvidia` (respaldo en `cordis.patch.yml.bak-20261220`).

- [2026-12-20] Expansión de `DSH_ALLOWED_REPOS` a los 16 repos Git de `/home/merolhack/fl` y análisis de performance:
   - **`.env` actualizado (ignorado por Git):** añadidos los 16 repositorios Git de `/home/merolhack/fl` (`acurast` .. `xeon-nexus-sentinel`); excluidos 5 directorios sin `.git` (`aider-cli`, `frutadeshidratada`, `github`, `open-fiscal-mx`, `pan.senado.gob.mx`). Validado con `CHECK_ONLY=1 bash scripts/start-ollama-agent.sh` (`Runtime deps: OK`).
   - **Análisis de performance (`dsh_runner.py`):** impacto prácticamente nulo (`frozenset` cargado una vez al inicio, validación O(1), ~300 B extra en JSON, límite fijo de 1 worker secuencial). Documentado el riesgo de seguridad (mayor radio de impacto mitigado por Bearer + Tailscale `tailnet only` + sin `git push`) y la recomendación de ajustar `sandbox-policy.workspaceRoot` global en `~/.dsh/cordis.patch.yml` a `/home/merolhack/fl`.
   - **Wiki actualizada:** `wiki/guides/common-operations-prompts-and-executors.md`.

- [2026-12-20] Desacoplo de `DSH_ALLOWED_REPOS` fuera de `.env` (fix `dsh-app-boot`), `sandbox-policy` global y arranque en vivo:
   - **`sandbox-policy` global actualizado:** `/home/merolhack/.dsh/cordis.patch.yml` → `workspaceRoot: /home/merolhack/fl` (respaldo `.bak-20261220`).
   - **Hallazgo y fix `dsh-app-boot`:** `dsh 0.3.0-rc.4` rechaza cualquier variable `DSH_*` dentro del `.env` del CWD. Movido `DSH_ALLOWED_REPOS` (16 repos Git) a `~/.config/xeon-nexus/ollama-agent.env` (`chmod 600`) y actualizado `scripts/start-ollama-agent.sh` (`load_env_file` opcional). Verificado `CHECK_ONLY=1` (`16` repos, `Runtime deps: OK`) y `dsh --profile web-0.3-test --dump-config` desde `xeon-nexus-sentinel` (`exit=0`).
   - **Documentado en:** `wiki/concepts/dsh-litellm-troubleshooting-and-quirks.md`.
   - **Daemons verificados en vivo:** `ollama-agent` (`:8765`, `16` repos, `5` servicios con `dsh-web: running`) y `dsh --profile web-0.3-test` (`:3080` → Tailscale `:8443`, `HTTP 401` pairing).

- [2026-12-20] Regla operativa en `AGENTS.md` (no pedir confirmación visual de NotebookLM):
   - Actualizada la Regla 5 y el paso 9 de `AGENTS.md`: tras sincronizar con Gemini Notebook, reportar resumen técnico (archivos, caracteres, SHA-256) y **proponer próximos pasos y pruebas BDD** en lugar de pedir verificación visual del cuaderno.

- [2026-12-20] Pruebas en vivo `BDD-1`..`BDD-4` y fix real en `ollama-agent/app/dsh_runner.py`:
   - **Bug detectado en `BDD-1`:** `dsh_runner.py` invocaba `orchestrate-feature.py` con `--max-tasks` (flag inexistente → `returncode: 2` en `0.04 s`) y sin `--auto-approve-plan` (riesgo de `EOFError` en `input()`). Corregido creando un `--config` YAML temporal (`max_tasks: <n>`, limpiado en `finally`) y añadiendo `--auto-approve-plan`.
   - **Test de regresión y validación:** `ollama-agent` unittest → **`35/35 OK`** (`0.773 s`). Re-ejecución `BDD-1` en vivo sobre `cadensa-web` → **`PASS`** (`POST 202` → `running` → `DELETE 200 cancelling` → `cancelled`, `rc=-15`, repo limpio).
   - **`BDD-2` / `BDD-3` / `BDD-4`:** Planner `nemotron-super-vl-nvidia` (`PASS`, JSON válido), Executor `nemotron-lightning-nvidia` no-streaming (`ReadTimeout >40 s`, usar streaming en `dsh`), Tailscale Serve HTTPS (`BDD-3A/3B/3C PASS`), higiene 16 repos (`9` limpios / `7` sucios).

- [2026-12-20] Job E2E `dsh` sobre `acurast` → catch `PATH` `nvm` en `start-ollama-agent.sh` y cierre pre-HP ProLiant:
   - **Hallazgo real en `orchestrator-reports/logs/20261220-120833-t1.log`:** `timeout: failed to run command 'dsh': No such file or directory` (`rc=4`, `8.21 s`) porque `wsl.exe` no carga `nvm` en `PATH`.
   - **Fix en `scripts/start-ollama-agent.sh`:** si `dsh` no está en `PATH`, añade automáticamente `$HOME/.nvm/versions/node/v24.*/bin` (o `*`). `acurast` permaneció limpio (`head=da6bf39`, `dirty=0`).
   - **Gemini Notebook sincronizado:** `68` archivos, `553,053` caracteres, SHA-256 `57979050421e...`.

- [2026-12-20] Validación remota, ajuste de energía CA y pausa WU en laptop Windows 11 + E2E BDD en producción (`12/12 PASS`):
   - **Antes (`validar-remoto.ps1`):** sin reinicio pendiente WU/CBS; `PauseUpdatesExpiryTime` vacío; plan `Gaming` con `STANDBYIDLE=0x00000000`, `VIDEOIDLE=0x00000384` (900 s), `LIDACTION` oculto en `/query`.
   - **Después (`aplicar-energia.ps1` + pausa manual WU completada):** `STANDBYIDLE=0x00000000`, `HIBERNATEIDLE=0x00000000`, `VIDEOIDLE=0x00000000`, `LIDACTION=0x00000000` (CA; DC `0x00000001` = suspender); **`PauseUpdatesExpiryTime: 2027-01-06T03:43:36Z`** (`ActiveHoursStart: 8`, `ActiveHoursEnd: 17`); `Tailscale` `Running`/`Automatic`.
   - **E2E BDD en producción (`2026-12-20 21:49`, `12/12 PASS`, `17 s`):** Plano 3 (`LiteLLM :4000` `200`, `Ollama :11434` `200` `0.40.25`), Plano 1 (Render `/api/health` `200` `0.3 s` `supabase=True`, JWT `401` en `/api/ai/summary` y `/api/agents/runs`), Plano 2 (Tailscale Serve `401` sin auth, `/api/models` `6` `litellm:*`, `/api/services` `5` con `dsh-web: running`, `/api/cbm/projects` `22`, allowlist `403`, `/api/agents/jobs` `16` repos, job `dsh` real `202` → `cancelled` `rc=-15`, `/api/chat` `propose_diff` SSE `stack=python`).
   - **Pendientes reales (NO realizados aún):** (1) prueba final desde `moto-g17-power` por datos móviles 4G/5G con tapa cerrada 2–3 min; (2) limpiar los 7 repos sucios (`servicio-pineda.com`, `freelancemexico`, `mach-playbook`, etc.) antes de abrirlos en `dsh web`; (3) Fase P2 en HP ProLiant (`AlmaLinux 9`) cuando se encienda el servidor físico.
   - **Documentación modular creada/actualizada:** `wiki/guides/remote-operations-windows11-laptop.md`, `wiki/guides/README.md` y `wiki/index.md`.

