---
type: system
title: "Banco de Pruebas agent-orchestration-bench (LiteLLM + Codebase Memory)"
description: "Análisis modular del proyecto paralelo /home/merolhack/fl/agent-orchestration-bench: proxy LiteLLM nativo en Windows, catálogo de 6 alias, límites gratuitos, Codebase Memory MCP, puente :4001 y resultados empíricos n=10."
tags: [agent-orchestration-bench, litellm, codebase-memory, ollama, nvidia-nim, groq, cohere, benchmark, dsh, opencode]
created: 2026-12-19
updated: 2026-12-19
status: active
---

# `agent-orchestration-bench` (LiteLLM + Codebase Memory + Benchmarks)

Proyecto paralelo en `/home/merolhack/fl/agent-orchestration-bench` diseñado para comparar orquestadores de agentes (`dsh`, `opencode`, `antigravity`) en tasa de éxito, consumo de cuota, caché de prompts, latencia y recursos locales bajo aislamiento `BENCH_RUN_AS=bench`.

> Documentación relacionada:
> - Scripts y automatizaciones en `~/.dsh/`: [dsh-local-scripts-and-automation.md](dsh-local-scripts-and-automation.md)
> - DeepSeek Harness (`0.3.0-rc.4`): [deepseek-harness-dsh.md](deepseek-harness-dsh.md)
> - Arquitectura unificada objetivo (Next.js + 8 componentes): [unified-remote-ai-agent-stack.md](../concepts/unified-remote-ai-agent-stack.md)
> - Observabilidad OpenTelemetry / Jaeger: [litellm-opentelemetry-jaeger-observability.md](litellm-opentelemetry-jaeger-observability.md)

---

## 1. Arquitectura de LiteLLM Proxy (Windows nativo vs Docker)

| Modalidad | Ubicación / Comando | Estado | Notas clave |
| :--- | :--- | :--- | :--- |
| **Windows nativo (principal)** | `C:\Users\lenin\Documents\AIDevelopment\ollama\qwen3-8b-8k\` (`127.0.0.1:4000`) | Activo | Plantillas en `scripts/windows/start-litellm.ps1` (interactivo) y `run-litellm-daemon.ps1` (Task Scheduler `LiteLLM-Proxy`). No consume los `15 GiB` de RAM de WSL2. |
| **Docker Compose (opcional)** | `docker compose --profile docker-proxy up -d` | Alternativa | Contenedor `bench-litellm` (`ghcr.io/berriai/litellm:main-stable`). **No levantar simultáneamente** con el nativo (conflicto en puerto `4000`). |
| **Puente auth SDK (`:4001`)** | `scripts/litellm_auth_bridge.py` (`ThreadingHTTPServer`, stdlib) | POC validado | Inyecta `Authorization: Bearer <LITELLM_MASTER_KEY>` porque `LocalOpenAIAgentConfig` de `google-antigravity 0.1.24` ignora `api_key` y `http_headers`. |

### Telemetría y callbacks (`custom_callbacks.py`)
- Registra cada llamada en `logs/llm_calls.jsonl` (ruta configurable vía `BENCH_LOG_PATH` / `BENCH_CALLS_LOG`).
- Campos capturados: `ts`, `alias`, `model`, `status`, `error`, `http_status`, `prompt_tokens`, `completion_tokens`, `cached_tokens`, `latency_s`.
- Coexiste con OpenTelemetry (`callbacks: ["otel", "custom_callbacks.proxy_handler_instance"]`) enviando trazas a `http://127.0.0.1:4318/v1/traces` (`OTEL_SERVICE_NAME=litellm-proxy`).
- `num_retries: 0` en `litellm_settings` para exponer los HTTP `429` reales en los logs en vez de ocultarlos.
- **Regla de red:** usar siempre `127.0.0.1`, nunca `localhost` (evita fallos IPv6 `::1` desde Node/Python en Windows y WSL2).

---

## 2. Catálogo de 6 alias LiteLLM y límites (`limits.yaml` + `RESEARCH.md`)

| Alias en proxy | Proveedor / Modelo real | Límite clave | Observaciones técnicas |
| :--- | :--- | :--- | :--- |
| `qwen3-agent-no-think` | `ollama_chat/qwen3:8b-agent` (`11434`) | Local (`8,188 MiB` VRAM) | **Regla crítica:** fijar `PARAMETER num_ctx 8192` en `Modelfile` (`6.2 GB`, `100% GPU`) y `think: false`. Con `16384` ocurre offload híbrido (`7.8 GB`, `20%/80% CPU/GPU`) y `cudaMalloc OOM`; LiteLLM con `drop_params: true` ignora `extra_body.options.num_ctx`. |
| `kimi-k3-pro-nvidia` | `openai/moonshotai/kimi-k3.1-pro` (NIM) | ~40 RPM compartido | Contexto largo vía `https://integrate.api.nvidia.com/v1`. |
| `nemotron-super-vl-nvidia` | `openai/nvidia/nemotron-3.5-super-vl-120b-a12b` (NIM) | ~40 RPM compartido | Multimodal / visión. |
| `nemotron-lightning-nvidia` | `openai/nvidia/nemotron-3.5-lightning-30b-a3b` (NIM) | ~40 RPM compartido | Alias por defecto de benchmark (`BENCH_MODEL`). |
| `groq-gpt-oss-120b` | `groq/openai/gpt-oss-120b` | 30 RPM, `1,000` RPD*, `200K` TPD, **`8K` TPM** | **Adaptador nativo `groq/` obligatorio** (evita HTTP `400` por `reasoning_content`). `8K TPM` es cuello de botella real en prompts agénticos. *Posible baja a `100` RPD sin confirmar. |
| `cohere-command-a-plus` | `openai/command-a-plus-05-2026` (Cohere) | Free tier (`limits.yaml`) | `436,000` tokens de contexto vía `https://api.cohere.ai/compatibility/v1`. |
| `openrouter-free` *(opcional)* | `openrouter/openai/gpt-oss-120b:free` | 20 RPM, `50` RPD | Comentado en `litellm_config.yaml`; los intentos fallidos cuentan contra cuota. |

> **Entorno medido:** Windows 11 (`i9-13900HX`, `31.7 GB` RAM, `RTX 4060 Laptop` `8,188 MiB` VRAM), WSL2 (`Ubuntu 20.04`, `15 GiB` RAM, `networkingMode=mirrored`, Python `3.8.10`, Docker `29.9.3`, `codebase-memory-mcp 0.9.0`). Todos los scripts del repo mantienen compatibilidad con Python 3.8+.

---

## 3. Integración con Codebase Memory MCP (`0.9.0`)

- **Proyecto original:** `DeusData/codebase-memory-mcp` (binario local con tree-sitter, 0 consumo de tokens para indexar).
- **Ruta binaria en WSL:** `/home/merolhack/.local/bin/codebase-memory-mcp`.
- **Nombre de grafo en bench:** `home-merolhack-fl-agent-orchestration-bench`.
- **Modo `stdio` (MCP):** `wsl.exe -d Ubuntu-20.04 -- /home/merolhack/.local/bin/codebase-memory-mcp`.
- **Modo UI HTTP opcional:** `--ui=true --port=9749` (puerto limpiado por `start-dsh-clean.sh` cuando queda ocupado).
- **Pre-indexado CLI sin gastar cuota:**
  ```bash
  /home/merolhack/.local/bin/codebase-memory-mcp cli index_repository '{"repo_path":"/ruta/al/repo"}'
  ```
- **Hallazgo A/B en benchmark:** solo OpenCode permite alternar `cbm on/off` vía `OPENCODE_CONFIG`. `dsh` y `antigravity` corren como `unmanaged` porque su config MCP es global. Además, dejar repos con cambios sin commitear puede hacer que el watcher de Codebase Memory reindexe en bucle.

---

## 4. Resumen de resultados empíricos (`results/REPORT*.md`)

### 4.1 `component-test` (`n = 10` por herramienta, `0` escapes, usuario `bench`)

| Reporte / Grupo | Modelo | `passed` | `clean_exit` | Mediana tiempo (s) | Mediana reqs LLM | Mediana input nuevo | `%` caché |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| `dsh` (`REPORT-3way`, `unmanaged`) | `nemotron-lightning-nvidia` | **10/10** | **10/10** | **52.05** | **16.5** | **38,652** | — |
| `opencode` (`REPORT-3way`, `cbm: off`) | `nemotron-lightning-nvidia` | **10/10** | 8/10 (2 `EPIPE`) | 100.0 | 26.0 | 127,775 | — |
| `antigravity` (`REPORT-3way`, lote aparte) | `gemini-4-neon-high` | **10/10** | **10/10** | 152.9 | N/A (directo) | N/A (cuota 5h) | — |
| `dsh` (`REPORT.md`, intercalado) | `nemotron-lightning-nvidia` | 9/10 | **10/10** | **55.60** | **17.5** | **35,892** | **91.4%** |
| `opencode` (`REPORT.md`, intercalado) | `nemotron-lightning-nvidia` | 9/10 | 8/10 (2 `EPIPE`) | 111.0 | 26.0 | 118,359 | 83.1% |

*En `REPORT.md`, `dsh` consumió significativamente menos input nuevo por corrida (`p Holm = 0.0090`, Cliff δ = `+0.80`) y menor input nuevo por petición (`2,251` vs `4,307`).*

### 4.2 Tareas con alta contención de cuota (`429` reales en NIM)

| Tarea (`n = 10`) | Herramienta | `passed` | `clean_exit` | Errores `429` | Mediana tiempo (s) |
| :--- | :--- | :---: | :---: | :---: | :---: |
| `api-health` | `opencode` | 3/10 | 7/10 | 189 | 301.0 |
| `api-health` | `dsh` | 0/10 | 4/10 | 104 | 67.5 (`p Holm = 0.0005`, δ `+0.94`) |
| `refactor-codebase-memory` | `opencode` | 5/10 | 4/10 | 345 | 529.0 |
| `refactor-codebase-memory` | `dsh` | 2/10 | 3/10 | 124 | 142.0 |

**Lección arquitectónica:** con `num_retries: 0` en LiteLLM, las pruebas revelan que el cuello de botella real para ejecución multi-agente sobre NIM son los **HTTP `429`** (~40 RPM compartidos). Un stack remoto robusto necesita cola/serialización de tareas, lectura de `limits.yaml` y fallback controlado (1 salto) entre proveedores.

---

## 5. Runbooks y scripts clave reutilizables

- `scripts/windows/start-litellm.ps1` y `run-litellm-daemon.ps1` (gestión de LiteLLM en Windows).
- `custom_callbacks.py` (logger JSONL reusable en `xeon-nexus-sentinel` o un colector hacia Render/Supabase).
- `scripts/analyze.py` (estadística reproducible Mann-Whitney + Holm + bootstrap, solo stdlib Python 3.8+).
- `scripts/preflight.sh`, `scripts/bench_user_setup.sh`, `scripts/isolation_check.sh`.
- Runbooks en `agent-orchestration-bench/wiki/runbooks/`: `full-stack-startup-guide.md`, `dsh-anti-loop-and-boundaries.md`, `dsh-all-models-litellm.md`, `cohere-litellm-provider.md`, `antigravity-sdk-litellm-bridge.md`.
