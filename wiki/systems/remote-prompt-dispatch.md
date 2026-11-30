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

El dashboard y el Cloud Relay actuales no pueden enviar prompts a los equipos de casa: el dashboard es una exportación estática, el Relay solo maneja login y telemetría y el daemon Linux solo publica muestras. Para un solo usuario móvil, el MVP más pequeño y seguro es mantener Android y ambos nodos en Tailscale y añadir un agente HTTP de inferencia de privilegio mínimo en cada equipo, accesible solo por HTTPS dentro de la tailnet. No se recomienda ampliar ahora el Relay gratuito con una cola en memoria ni exponer Ollama.

El agente debe aceptar exclusivamente trabajos de inferencia con modelos permitidos. Un prompt no debe ejecutar shell, scripts, herramientas MCP, lectura arbitraria de archivos ni URLs proporcionadas por el cliente.

## Evidencia del stack actual

| Componente | Evidencia del repositorio | Consecuencia |
|---|---|---|
| Dashboard | `output: 'export'`; [cliente API](../../dashboard/src/lib/api.ts) solo autentica y consulta `/api/telemetry/latest`. | Puede llamar a una API remota desde el navegador, pero no es un servidor ni tiene un proxy backend propio. |
| Cloud Relay | [rutas FastAPI](../../cloud-relay/app/main.py): raíz, salud, login, ingestión y lectura de telemetría. No contiene rutas de trabajos ni clientes de nodos. | No puede recibir, almacenar, entregar ni devolver prompts/resultados. |
| Estado del Relay | [TelemetryStore](../../cloud-relay/app/store.py) guarda hasta 100 muestras en RAM y se pierde al reiniciar. | No sirve como cola duradera ni como historial de jobs. |
| Agente AlmaLinux | [collector.py](../../server/daemon/collector.py) envía telemetría hacia el Relay; [unidad systemd](../../server/systemd/xeon-sentinel.service) lo ejecuta como `root`. | No reutilizar el daemon como receptor de comandos; cualquier agente nuevo debe estar separado y con usuario sin privilegios. |
| Inferencia en Windows | La Wiki documenta LiteLLM en `localhost:4000` y Ollama en `localhost:11434` en el stack Vixl/LiteLLM/Ollama. | La API de inferencia debe permanecer local; no exponer esos puertos a Internet ni aceptar que el cliente elija una URL de backend. |
| Acceso SSH | Los scripts de setup configuran Tailscale/OpenSSH y firewall, no agentes ni prompts. | SSH es una vía de administración separada; no habilita esta funcionalidad del dashboard. |

El contrato de las rutas existentes está en [API & Service Communication Contracts](../../.github/modernize/assessment/engines/facts/api-service-contracts.md).

## Validación de scripts y entorno

Auditoría CHECK-ONLY ejecutada el 2026-11-30:

| Entorno real | Resultado | Límite |
|---|---|---|
| Windows 11 Pro de esta sesión | Salida 0; PASS=1, WARN=4, FAIL=0. Confirmó Windows 11; Tailscale y el servicio `sshd` no están disponibles. La consulta de la característica OpenSSH requiere elevación. | No se instaló software ni se cambió firewall/servicios. No prueba acceso desde Telcel. |
| Ubuntu 20.04 en WSL | `bash -n` pasó. CHECK-ONLY terminó con salida 0; PASS=0, WARN=7, FAIL=0 e identificó que no es AlmaLinux 9. | Es solo una comprobación de sintaxis y ejecución en WSL; no representa el HP físico. |
| HP ProLiant AlmaLinux 9 | Sin ejecución en este turno. | La validación física sigue pendiente. |

Los logs se generaron en la ubicación de cada script y se leyeron. La auditoría confirma que los scripts no aplicaron cambios; no se debe marcar la configuración remota como lista hasta ejecutarlos en los hosts físicos y completar una prueba desde Android por Telcel.

## MVP recomendado: acceso directo por Tailscale

Flujo propuesto:

1. El usuario activa Tailscale en Android. Windows y AlmaLinux se autentican en la misma tailnet, con ACL limitadas a la identidad del usuario y a los puertos de cada agente.
2. El dashboard estático hace `POST` HTTPS al agente del nodo elegido mediante un nombre privado de Tailscale Serve. El agente no debe estar publicado en la WAN ni escuchar en una interfaz pública.
3. El agente valida tamaño del prompt, formato, cuota, timeout y modelo contra una lista fija. Rechaza parámetros de destino arbitrarios.
4. El agente llama únicamente a Ollama en `127.0.0.1:11434`; nunca pasa una petición desde el navegador directamente al puerto de Ollama.
5. El agente devuelve estado y respuesta, preferiblemente mediante un identificador de trabajo con polling/SSE. Si se requiere recuperación tras desconexión del teléfono, registrar estado y resultado localmente con SQLite; no depender del estado de React.

Para este uso individual, el transporte puede ser síncrono con streaming si el modelo responde rápido. Si la desconexión móvil no debe perder un trabajo, el agente debe tener un pequeño registro local durable con estados `queued`, `running`, `succeeded`, `failed` y `cancelled`, más expiración e idempotencia. La cola local no sustituye una cola compartida entre dispositivos.

**Condiciones de seguridad del MVP:**

- Tailscale ACL más autenticación/autorización del agente; un login visual del dashboard no es una frontera de seguridad del host.
- HTTPS para el endpoint privado, CORS limitado al origen exacto del dashboard y el entorno de desarrollo; nunca `*` junto con credenciales.
- Tokens distintos por nodo, guardados en el sistema operativo; no incrustarlos en JavaScript estático, URL, logs o historial del navegador.
- Ejecutar agentes separados de los daemons privilegiados, con cuenta de servicio no administradora/root.
- Allowlist de modelos locales; límites de longitud, tokens de salida, concurrencia, frecuencia y duración; cancelación y errores explícitos.
- No registrar texto completo de prompts/respuestas por defecto; auditar `job_id`, nodo, modelo, estado, duración y errores saneados.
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
| Estado actual del proyecto | Requiere agentes nuevos y API privada nueva | Requiere además reemplazar la persistencia volátil del Relay |

**Recomendación:** empezar con Tailscale directo y un servicio de inferencia limitado por host. Reconsiderar el Relay solo cuando sea requisito enviar trabajos sin VPN, conservarlos centralmente o admitir varios usuarios. No usar el dashboard como consola de shell.

## Consultas de modelos en esta ejecución

Se envió únicamente una pregunta de arquitectura genérica, sin código del repositorio, nombres de host, credenciales ni tokens.

| Fuente | Resultado verificable |
|---|---|
| Ollama local | `/api/tags` respondió y mostró modelos instalados. La petición de arquitectura a `qwen3:8b-8k` agotó el límite de 10 s sin respuesta. `gemma4:cloud` devolvió HTTP 402 Payment Required. No se obtuvo recomendación de esos modelos. |
| NVIDIA NIM | No hay herramienta de consulta NVIDIA disponible en esta sesión; no se obtuvo respuesta. |
| Groq | No hay herramienta de consulta Groq disponible en esta sesión; no se obtuvo respuesta. |
| Gemini Notebook | El modo `--ask-only` se detuvo manualmente tras unos 30 s y no devolvió respuesta. No fue un timeout del servidor: `ask_question` tiene un límite configurado de 120 s y el intento no llegó a él. No se sincronizó esta página. |

La comparación anterior documentada en [remote-admin-android-cloud-relay.md](./remote-admin-android-cloud-relay.md) registra una consulta previa de Gemini Notebook que recomendó VPN overlay y SSH/Cockpit para el Xeon, con escritorio remoto como respaldo visual de Windows. Es contexto histórico, no una respuesta obtenida en esta revalidación.

No se enviaron prompts de usuario destinados a ejecutarse en los nodos. La pregunta de arquitectura a NotebookLM sí se intentó con texto genérico saneado, pero no devolvió respuesta. La sincronización de esta página queda pendiente: el endpoint de mutación del sincronizador tiene un timeout configurado de 120 s, incompatible con el límite de red de 10 s aplicado en esta sesión; no se forzó una operación remota larga.

## Pasos siguientes

1. Ejecutar los scripts CHECK-ONLY directamente en Windows con elevación y en el HP AlmaLinux 9; leer ambos logs.
2. Instalar y probar Tailscale en Android y los dos nodos; validar desde Telcel con Wi-Fi apagado.
3. Definir modelo(s) autorizados, tamaño máximo de prompt, tiempo máximo y política de historial antes de implementar el agente.
4. Implementar un agente mínimo por host, separado del daemon de telemetría, con HTTPS privado, autenticación de dispositivo, logs saneados y solo inferencia local.
5. Añadir UI móvil para elegir nodo, enviar prompt, cancelar y ver estado; probar desconexiones y reinicios antes de viajar.
6. Diseñar la cola Cloud Relay solo si el uso sin VPN o la persistencia centralizada se convierte en requisito.
