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
>      * **Secretos (`.env`, tokens, llaves SSH, PII/fiscal) u offline (≤ 1.5 KB):** **`ai-router` → `delegar_ia(prompt, task_type="offline", sensitive=True)`** (`ollama-local` / **`qwen3:8b-agent`** vía `/api/chat`, `think: false`, **fail-closed** sin fallback a nube). El MCP directo `ollama-local` (`consultar_modelo_local`) está `disabled: true` por defecto en `mcp_profile.ps1` (`-Add ollama-local` bajo demanda). Endpoint de verificación: `http://127.0.0.1:11434`. Prohibido invocar `ollama run` interactivo en consola.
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
