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
