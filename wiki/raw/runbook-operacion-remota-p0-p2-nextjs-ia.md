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
