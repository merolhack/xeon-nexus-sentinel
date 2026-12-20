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
