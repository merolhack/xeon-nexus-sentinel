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
