---
title: Observabilidad de LiteLLM con OpenTelemetry y Jaeger
type: system
status: active
updated: 2026-12-03
tags:
  - litellm
  - opentelemetry
  - jaeger
  - observability
  - ollama
---

# Observabilidad de LiteLLM con OpenTelemetry y Jaeger

Documentación modular de la integración de trazado distribuido para el proxy **LiteLLM** mediante **OpenTelemetry (OTLP HTTP)** y **Jaeger All-in-One** en el nodo local.

---

## 1. Arquitectura de Trazado

```text
Cliente (Aider CLI / Vixl / curl)
        │  HTTP POST /v1/chat/completions (:4000)
        ▼
LiteLLM Proxy (callback: "otel")
        │  OTLP HTTP POST /v1/traces (:4318)
        ▼
Jaeger All-in-One (Collector + Query UI :16686)
```

- **Proxy LiteLLM:** `http://127.0.0.1:4000`
- **Collector OTLP HTTP:** `http://localhost:4318/v1/traces`
- **Jaeger UI:** `http://localhost:16686`

---

## 2. Dependencias en `litellm-env`

Al habilitar `callbacks: ["otel"]` en LiteLLM, el entorno virtual `C:\Users\lenin\Documents\AIDevelopment\ollama\qwen3-8b-8k\litellm-env` requiere los paquetes de OpenTelemetry (sin ellos LiteLLM falla al arrancar con `ModuleNotFoundError: No module named 'opentelemetry.sdk'`):

```powershell
& "C:\Users\lenin\Documents\AIDevelopment\ollama\qwen3-8b-8k\litellm-env\Scripts\pip.exe" install opentelemetry-api opentelemetry-sdk opentelemetry-exporter-otlp
```

---

## 3. Configuración en `config.yaml`

En `C:\Users\lenin\Documents\AIDevelopment\ollama\qwen3-8b-8k\config.yaml`:

```yaml
litellm_settings:
  drop_params: true
  callbacks: ["otel"]
  fallbacks:
    - groq-gpt-oss-120b: ["qwen3-agent-no-think"]

otel:
  exporter: otlp_http
  endpoint: http://localhost:4318/v1/traces
```

---

## 4. Verificación Funcional (2026-12-03)

Prueba ejecutada desde WSL2 contra LiteLLM (`qwen3-agent-no-think` → `ollama_chat/qwen3:8b-8k`):

```bash
curl -X POST http://localhost:4000/v1/chat/completions \
  -H "Authorization: Bearer <TOKEN_LOCAL>" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "qwen3-agent-no-think",
    "messages": [{"role": "user", "content": "Hola, esto es una prueba de Jaeger"}]
  }'
```

- **Resultado:** `HTTP 200 OK` (`prompt_tokens: 25`, `completion_tokens: 58`, `total_tokens: 83`).
- **Jaeger UI (`http://localhost:16686`):** accesible y mostrando trazas activas.

---

## 5. Variables de Entorno en `start-litellm.ps1` y Validación de Trazas `litellm-proxy`

En la verificación inicial de Jaeger UI solo aparecía `Service (1): jaeger-all-in-one` (trazas internas de la propia UI). Para que LiteLLM exporte sus spans con nombre de servicio propio, se añadieron en `C:\Users\lenin\Documents\AIDevelopment\ollama\qwen3-8b-8k\start-litellm.ps1`:

```powershell
$env:OTEL_EXPORTER = "otlp_http"
$env:OTEL_ENDPOINT = "http://127.0.0.1:4318/v1/traces"
$env:OTEL_SERVICE_NAME = "litellm-proxy"
```

### Validación confirmada en Jaeger (`2026-12-03`)
Tras reiniciar LiteLLM con estas variables y enviar una petición de prueba (`"Responde solo OK"`, `22` tokens totales):
- **`GET http://127.0.0.1:16686/api/services`:** devolvió `["jaeger-all-in-one", "litellm-proxy"]`.
- **`GET http://127.0.0.1:16686/api/traces?service=litellm-proxy&limit=5`:** confirmó la traza `b1e5e93535fc0c151bc19aca94e9e68d` (`operationName: raw_gen_ai_request`, tags `llm.ollama_chat.*`).

Comandos rápidos de verificación en PowerShell:
```powershell
(Invoke-WebRequest -Uri "http://127.0.0.1:16686/api/services" -UseBasicParsing -TimeoutSec 5).Content
(Invoke-WebRequest -Uri "http://127.0.0.1:16686/api/traces?service=litellm-proxy&limit=5" -UseBasicParsing -TimeoutSec 5).Content
```
