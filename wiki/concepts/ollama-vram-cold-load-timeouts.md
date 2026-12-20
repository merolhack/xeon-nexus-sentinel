---
type: concept
title: "Latencia por Carga Fría en VRAM (Ollama RTX 4060) y Mitigaciones Operativas"
description: "Diagnóstico empírico del timeout inicial (>25–30 s) en qwen3:8b-agent/qwen3:8b-8k por carga fría en VRAM de la RTX 4060 (8 GB), comparativa frío vs caliente (83–285 ms) y mitigaciones prácticas."
tags: [ollama, vram, rtx-4060, cold-start, timeout, observability, bdd, troubleshooting]
created: 2026-12-20
updated: 2026-12-20
status: active
---

# Latencia por Carga Fría en VRAM (Ollama RTX 4060)

Registro operativo del comportamiento observado el `2026-12-20` durante la suite **BDD/E2E** sobre `ollama-agent` (`127.0.0.1:8765`) → `Ollama` (`127.0.0.1:11434`).

> **Conclusión clave:** Un timeout inicial `> 25–30 s` en `qwen3:8b-agent` / `qwen3:8b-8k` **no indica un fallo de configuración** ni de red; corresponde a la **carga fría del modelo en VRAM** cuando Ollama lo descarga por inactividad (`expires_at`).

---

## 1. Evidencia empírica medida (`2026-12-20`)

| Prueba | Estado VRAM | Latencia | Resultado |
| :--- | :--- | ---: | :--- |
| `ollama-agent` → `qwen3:8b-agent` (`BDD-6`, `BDD-7`) | Frío (no cargado) | `30,017 ms` | Timeout (`OLLAMA_TIMEOUT.read = 30.0 s`) |
| Directo `127.0.0.1:11434/api/chat` (`think: false`) | Frío (no cargado) | `> 25,000 ms` | Timeout del cliente |
| Directo `127.0.0.1:11434/api/chat` (`think: false`) | **Caliente** (`6.18 GB` VRAM) | **`285 ms`** | `HTTP 200`, `reply='OK'` |
| `ollama-agent` → Privacy Gatekeeper (`BDD-6`) | **Caliente** | **`398 ms`** | `HTTP 200`, `provider=ollama`, `model=qwen3:8b-agent` |
| `ollama-agent` → Ollama local (`BDD-7`) | **Caliente** | **`91 ms`** | `HTTP 200`, `model=qwen3:8b-8k`, `reply='OK'` |
| `ollama-agent` → LiteLLM (`BDD-8`, `nemotron-lightning-nvidia`) | Frío / Caliente | `9,238 ms` / **`1,212 ms`** | `HTTP 200`, `done=True`, `reply='OK'` |

### Estado de GPU verificado (`nvidia-smi` + `GET /api/ps`)
- **GPU:** `NVIDIA GeForce RTX 4060 Laptop GPU` (`8,188 MiB` VRAM total)
- **Uso con modelo cargado:** `6,017 MiB` en `nvidia-smi` (`6,186,378,198` bytes en `/api/ps`)
- **Modelo residente:** `qwen3:8b-8k` (`context_length: 8192`)

---

## 2. Por qué ocurre frecuentemente

1. Ollama mantiene los modelos en VRAM durante un tiempo limitado por defecto (`keep_alive` ≈ `5 m`, visible en `expires_at` de `GET /api/ps`).
2. `qwen3:8b-8k` ocupa ~`6.18 GB` de los `8 GB` disponibles en la RTX 4060, por lo que cualquier recarga desde disco tras un periodo de inactividad requiere varios segundos o supera los `30 s` bajo carga de Windows/WSL.
3. `ollama-agent` actualmente define `OLLAMA_TIMEOUT.read = 30.0 s` en `ollama-agent/app/providers.py`, suficiente en caliente (`91–398 ms`) pero justo en el primer arranque frío.

---

## 3. Diagnóstico rápido antes de asumir un error

En PowerShell (Windows):

```powershell
# Ver si el modelo está cargado en VRAM y cuándo expira
(Invoke-RestMethod -Uri "http://127.0.0.1:11434/api/ps" -TimeoutSec 5).models |
  Select-Object name, size_vram, context_length, expires_at

# Verificar memoria libre en RTX 4060
nvidia-smi --query-gpu=name,memory.used,memory.total,utilization.gpu --format=csv
```

*(Nota: en PowerShell, si el binario `ollama` no está en `PATH`, usar siempre la API HTTP `127.0.0.1:11434/api/ps` y `/api/tags`).*

---

## 4. Mitigaciones recomendadas (de menor a mayor impacto)

1. **Reintento / warmup esperado en pruebas:** al ejecutar suites BDD/E2E o la primera consulta tras `>5 min` de inactividad, hacer un ping previo (`"Responde solo OK"`, timeout `60 s`) antes de medir latencia.
2. **Aumentar `OLLAMA_TIMEOUT.read` en frío (opcional):** elevar de `30 s` a `60 s` en `ollama-agent/app/providers.py` solo si el usuario desea absorber el arranque frío sin fallo en la primera llamada.
3. **Configurar `OLLAMA_KEEP_ALIVE` en Windows (opcional):** definir p. ej. `30m` para sesiones de trabajo continuas si no se requiere liberar VRAM para otra aplicación GPU.

---

## 5. Referencias relacionadas

- [ollama-agent-litellm-cbm-bridge.md](../systems/ollama-agent-litellm-cbm-bridge.md) — Backend `ollama-agent`, modo `litellm:<alias>` y bridge `/api/cbm/*`.
- [local-services-control-panel.md](../systems/local-services-control-panel.md) — Control allowlisted de servicios WSL2.
- [execution-timeouts-and-anti-hang-patterns.md](execution-timeouts-and-anti-hang-patterns.md) — Política estricta de timeouts anti-bloqueo.
- [runbook-operacion-remota-p0-p2-nextjs-ia.md](../raw/runbook-operacion-remota-p0-p2-nextjs-ia.md) — Runbook P0–P2.
