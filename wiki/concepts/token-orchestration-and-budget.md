---
type: concept
title: "Orquestación Eficiente de Tokens, Cuotas y Contexto Mínimo"
description: "Matriz de asignación por categoría, bloques de contexto por stack, fallback único ante 429/529, telemetría JSONL con alerta al 20% y extracción granular"
tags: [orchestration, tokens, budget, telemetry, codebase-memory, mcp]
created: 2026-12-02
updated: 2026-12-08
---

# Orquestación Eficiente de Tokens, Cuotas y Contexto Mínimo

## 1. Matriz de Asignación por Categoría

| Categoría | Proveedor / Modelo Primario | Fallback Único (`429/529`) | Regla de Control |
| :--- | :--- | :--- | :--- |
| `arquitectura` | `nvidia:moonshotai/kimi-k3.1-pro` | `nvidia:lightning` → `groq:gpt-oss-120b` → coordinador | Máx. 1 planificación + 1 revisión final |
| `edicion_codigo` | `nvidia:nvidia/nemotron-3.5-lightning-30b-a3b` | `groq:gpt-oss-120b` → `ollama-local` | Tope de 6 ciclos edición/test |
| `boilerplate` | `groq:openai/gpt-oss-120b` | `groq:qwen` → `ollama-local` | 1 artefacto = 1 llamada |
| `secretos_offline` | `ollama-local` (`qwen3:8b-agent`, `offline_only=True`, ≤ 1.5 KB) | Ninguno (fail-closed, healthcheck `:11434`) | Nunca enviar a nube |
| `vision` | `nvidia:nvidia/nemotron-3.5-super-vl-120b-a12b` | `nvidia:lightning` → coordinador | 0 MB VRAM local |
| `navegacion` | `nvidia:nvidia/nemotron-3.5-lightning-30b-a3b` | `groq:openai/gpt-oss-120b` → `ollama-local` | Enrutado económico (P3.2) |
| `auditoria` | `codebase-memory` + `groq-cloud` | `ollama-local` | Verificar en grafo antes de leer |
| `documentacion_wiki` | Ejecutor económico (`groq` / `lightning`) | `ollama-local` | Revisión final por coordinador |

---

## 2. Bloques de Contexto Mínimo por Stack

Implementado en `ollama-agent/app/providers.py` (`build_minimal_context_block(stack)`):

- **Común:** Sin secretos hardcodeados; sin LaTeX; salida directa sin preámbulo ni bloque de pensamiento; 1 artefacto por llamada; diff mínimo; tests antes de refactor.
- **`nodejs`:** Node.js v20+; respeta ESM o CommonJS detectado; sin dependencias npm nuevas; timeout 8s; fetch nativo + AbortController.
- **`python`:** Python 3.11+; type hints; respeta poetry/pip detectado; pytest/unittest para tests; sin dependencias nuevas; timeouts explícitos; sin prints de depuración.
- **`wordpress`:** PHP 8+; estándares WordPress; no editar core; usar hooks/filtros; nonces y sanitización/escape obligatorios; WP-CLI para operaciones; no SQL directo sin `prepare()`.
- **`otro`:** Declara convenciones detectadas antes de generar código; si faltan, pide confirmación.

---

## 3. Telemetría JSONL, Cuotas y Extracción Granular

- **Registro unificado:** Tanto `ollama-agent/app/telemetry.py` como `mcp_telemetry.py` registran en `%LOCALAPPDATA%\Xeon-Nexus-Sentinel\logs\agent-telemetry.jsonl`: `timestamp`, `category`, `provider`, `model`, `calls`, `est_in_tokens`, `est_out_tokens`, `retries`, `truncated`, `duration_ms`, `status`, `quota_remaining_pct`, `quota_alert`, `stack` y `has_line_range`.
- **Resumen y alerta al 20%:** Si `quota_remaining_pct <= 20.0`, se activa `quota_alert: true`. El endpoint autenticado `GET /api/telemetry/summary` expone el resumen de los últimos 7 días (`by_provider`, `by_category`, `quota_alert_active`) para el Dashboard.
- **Auditoría semanal y CI:** `scripts/audit-telemetry.py` (Python stdlib, solo lectura) genera el informe semanal en `wiki/synthesis/`. La suite de `ollama-agent` (`20/20`) y `scripts/scan-secrets.sh repo` se validan automáticamente en `.github/workflows/ollama-agent-ci.yml`.
- **Extracción granular (`ollama-agent/app/projects.py`):** Los archivos adjuntos admiten sufijo `#L<inicio>-L<fin>` (ej. `app/main.py#L10-L45`), permitiendo consultar primero `codebase-memory` (`search_graph`, `get_code_snippet`) y enviar únicamente el rango necesario sin desperdiciar tokens en archivos completos.
- **Punto de entrada único (`ai-router`) y gobernanza operativa:** Delegar tareas mecánicas mediante `ai-router` → `delegar_ia(prompt, task_type, sensitive)` (`groq-cloud` `openai/gpt-oss-120b`/`20b` para copy/docs/diffs sin secretos con fallback `nvidia-nim` `lightning`; `nvidia-nim` `lightning`/`super_vl` para arquitectura P0–P3/visión; `ollama-local` `qwen3:8b-agent` `offline_only=True` fail-closed ≤ 1.5 KB para secretos u offline).
- **Control de historial y anti-quoting WSL:** 1 sola fase por conversación (handoff ≤ 2 KB + `/compact` o conversación nueva al cambiar de fase). En PowerShell 5.1 → WSL, prohibido pasar comillas dobles anidadas o pipes `|` inline en `wsl.exe -- bash -c`; usar scripts dedicados como `scripts/mcp_budget_ledger.py` (`npm run ops:ledger`) y `scripts/clean_ntfs_zones.py` (`npm run ops:clean-ntfs`).
