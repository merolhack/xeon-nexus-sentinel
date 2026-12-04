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
