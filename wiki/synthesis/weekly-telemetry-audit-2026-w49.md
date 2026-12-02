---
type: synthesis
title: "Auditoría Semanal de Telemetría JSONL — 2026 W49"
description: "Resumen de consumo por proveedor/modelo, latencias, tasa de fallback y recomendaciones tras P2 y P3.2"
tags: [telemetry, audit, tokens, quota, fallback]
created: 2026-12-02
updated: 2026-12-02
---

# Auditoría Semanal de Telemetría JSONL — 2026 W49

Generado en modo solo lectura con `scripts/audit-telemetry.py --days 7 --format markdown` sobre `%LOCALAPPDATA%\Xeon-Nexus-Sentinel\logs\agent-telemetry.jsonl`.

## 1. Métricas Consolidadas (últimos 7 días)

- **Total de llamadas:** `51`
- **Tasa de fallback:** `11.76%` (`6` reintentos; todos en `ollama` y resueltos en 1 solo salto)
- **Truncamientos:** `0` — debido a la aplicación de la regla `1 artefacto = 1 llamada` y límites acotados de salida, sin solicitudes multi-artefacto.
- **Alertas de cuota <= 20%:** `0` reales — no hubo cuota real bajo umbral durante W49; la alerta `<= 20%` quedó verificada mediante el test unitario `test_telemetry_summary_endpoint_exposes_quota_alert` (simulando `quota_remaining_pct = 15.0` → `quota_alert: true` en JSONL y en `GET /api/telemetry/summary`).
- **Llamadas con rango granular `#L`:** `1`

## 2. Línea Base P2 vs P3 por Proveedor y Modelo

| Fase / Ventana | Proveedor | Modelo | Llamadas | Tokens In | Tokens Out | Latencia media (ms) | Reintentos |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| P2 (pruebas + local) | `groq` | `groq:openai/gpt-oss-120b` | 6 | 30 | 21 | 0.0 | 0 |
| P2 (pruebas + local) | `ollama` | `qwen3:8b-8k` / `qwen3:8b-agent` | 44 | 372 | 129 | ~28.6 (sim) / 3756.3 (local) | 6 |
| P2 (pruebas) | `ollama-local` | `qwen3:8b-8k` | 1 | 1 | 0 | 0.0 | 0 |
| P3 (W50 objetivo) | Todos | + `navegacion`, `stack`, `#L` | — | — | — | Por medir en tráfico real | Máx. 1 salto |

## 3. Latencia Media por Categoría

| Categoría | Latencia media (ms) |
| :--- | ---: |
| `arquitectura` | 0.0 |
| `boilerplate` | 0.0 |
| `edicion_codigo` | 28.6 |
| `secretos_offline` | 3756.3 |

## 4. Recomendaciones a la Matriz de Fallback (sin modificar `providers.py` en P3.3)

1. **Mantener el límite de 1 salto ante `429/529`:** Los `6` reintentos registrados en `ollama` corresponden a pruebas controladas de fallback y timeout; no hubo bucles.
2. **Evaluar `navegacion` en W50:** Si los prompts de `navegacion` sin archivos WSL consumen más latencia en `nvidia:lightning`, considerar priorizar `groq:openai/gpt-oss-120b` en una fase posterior.

## 5. Referencias

- Política y matriz: [token-orchestration-and-budget.md](../concepts/token-orchestration-and-budget.md)
- Índice maestro: [index.md](../../index.md)
