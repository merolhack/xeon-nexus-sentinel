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
