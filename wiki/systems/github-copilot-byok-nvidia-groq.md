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
