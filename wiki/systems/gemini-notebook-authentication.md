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
