---
type: system
title: "Plugin dsh-orchestrator (@aiwayds/dsh-orchestrator 1.8.1)"
description: "Configuración, arquitectura planner-executor-review y riesgos operativos del plugin @aiwayds/dsh-orchestrator en el perfil web-0.3-test de DeepSeek Harness."
tags: [dsh-orchestrator, deepseek-harness, dsh, multi-agent, planner-executor, litellm, cordis]
created: 2026-12-19
updated: 2026-12-19
status: active
---

# Plugin `dsh-orchestrator` (`@aiwayds/dsh-orchestrator@1.8.1`)

Componente de orquestación multi-rol instalado en el perfil `web-0.3-test` de **DeepSeek Harness** (`0.3.0-rc.4`). Implementa un ciclo **planner → executor → review** con cambio de rol en la capa de loop, activable desde el selector de modelo (`dsh-orchestrator / orchestrator`) o con el comando `/orchestrator on`.

> Relacionado:
> - Entorno host y perfiles `dsh`: [deepseek-harness-dsh.md](deepseek-harness-dsh.md)
> - Runbook LiteLLM: [dsh-litellm-multi-provider.md](../runbooks/dsh-litellm-multi-provider.md)
> - Acceso remoto y seguridad: [dsh-remote-connection-and-security.md](../concepts/dsh-remote-connection-and-security.md)

---

## 1. Ficha técnica y dependencias

| Propiedad | Valor |
| :--- | :--- |
| Paquete | `@aiwayds/dsh-orchestrator` |
| Versión instalada | `1.8.1` |
| Repositorio upstream | `https://github.com/fan56/dsh-orchestrator` |
| ID de entrada Cordis | `dsh-orchestrator` |
| Visibilidad en UI | Menú lateral `Orchestrator` (plataforma `web`) |
| Inyección cliente | `dsh-client-ui-plugin-manager`, `dsh-client-ui-settings`, `dsh-client-connection`, `dsh-api-remotes` |
| Compatibilidad peer | `@deepseek-ai/cordis ~4.2.0`, `@deepseek-ai/dsh-* >=0.3.0-rc.1 <0.4.0`, `schemastery ^3.20.0` |

En `web-0.3-test`, la entrada `agent-default-model` redirige automáticamente las sesiones nuevas hacia este plugin:

```yaml
- id: agent-default-model
  name: "@deepseek-ai/dsh-agent-default-model"
  config:
    provider: dsh-orchestrator
    model: orchestrator
```

---

## 2. Arquitectura planner → executor → review

```text
[Prompt del usuario en Workspace]
            │
            ▼
  [Planner: litellm / cohere-command-a-plus]   (436K contextWindow)
  Descompone objetivos, genera plan y criterios
            │
            ▼
  [Executor: litellm / nemotron-lightning-nvidia]  (131K contextWindow)
  Ejecuta pasos/tool calls hasta completar tarea
            │
            ▼ (hasta maxReviewRounds: 2)
  [Review Loop]
  Evalúa resultados, errores (toolFailThreshold: 2) y cierre
```

### Persistencia dual observada

La configuración activa existe simultáneamente en dos archivos del perfil `web-0.3-test`:
1. `~/.dsh/profiles/web-0.3-test/cordis.patch.yml` (bloque `- id: dsh-orchestrator`, fuente autoritativa del árbol Cordis).
2. `~/.dsh/profiles/web-0.3-test/dsh-orchestrator.config.json` (espejo serializado JSON generado por la interfaz del plugin).

**Regla operativa:** si se edita manualmente `cordis.patch.yml`, verificar después que `dsh-orchestrator.config.json` y `dsh --profile web-0.3-test --dump-config` reflejen los mismos valores para evitar desincronización.

---

## 3. Parámetros configurados en `web-0.3-test`

| Parámetro | Valor actual | Significado y evaluación |
| :--- | :--- | :--- |
| `enabled` | `true` | Plugin activo al arrancar el perfil |
| `planner.provider` / `model` | `litellm` / `cohere-command-a-plus` | Ventana de `436,000` tokens (free tier); adecuado para planificación larga |
| `executor.provider` / `model` | `litellm` / `nemotron-lightning-nvidia` | Ventana de `131,072` tokens vía NIM; buena latencia para iteración |
| `combos` | `{}` | Sin combinaciones alternativas definidas |
| `executorStepCap` | `0` | Sin límite máximo de pasos por ejecución |
| `toolFailThreshold` | `2` | Umbral de fallos de herramienta antes de escalar/detener |
| `maxReviewRounds` | `2` | Máximo 2 rondas de revisión automática |
| `workspaceScoped` | `false` | Configuración global compartida entre todos los workspaces |
| `workspaces` | `{}` | Sin overrides específicos por repositorio |
| `plannerSkills` / `plannerExtraTools` | `[]` / `[]` | Sin skills ni tools extra asignados al planner |
| `quotaEnabled` | `false` | Control interno de cuotas desactivado |
| `askStyle` | `none` | Sin pausas interactivas de estilo pregunta |
| `parallelEnabled` | `false` | Ejecución estrictamente secuencial |
| `maxParallelTasks` | `3` | Tope reservado si se activa paralelismo |
| `taskTimeoutMs` | `300000` | Timeout de 5 minutos por tarea |
| `parallelFailurePolicy` | `continue` | Política prevista ante fallo en tareas paralelas |

---

## 4. Riesgos operativos y recomendaciones

1. **`executorStepCap: 0` + `quotaEnabled: false` con proveedores gratuitos:**
   Un bucle anómalo del ejecutor puede agotar rápidamente los límites diarios/minuto de capas gratuitas (Cohere free tier, NVIDIA NIM o Groq). Recomendación: evaluar un tope prudente (por ejemplo, `15–25` pasos) o activar seguimiento de cuotas en LiteLLM/observabilidad (ver [litellm-opentelemetry-jaeger-observability.md](litellm-opentelemetry-jaeger-observability.md)).
2. **`workspaceScoped: false` en entorno multi-repo:**
   Dado que `dsh` gestiona varios workspaces (`xeon-nexus-sentinel`, `freelancemexico`, `dqro.mx`, `agent-orchestration-bench`), habilitar `workspaceScoped: true` en el futuro permitiría asignar modelos o límites distintos según criticidad del repositorio.
3. **Paralelismo desactivado (`parallelEnabled: false`):**
   Correcto mientras se comparta cuota free-tier y se ejecute en modo de prueba `0.3.0-rc.4`; activar paralelismo incrementaría el riesgo de errores HTTP `429`.
4. **Cobertura de `toolFailThreshold: 2` y `taskTimeoutMs: 300000`:**
   Alineado con la política anti-hang del repositorio; ante fallos repetidos de herramientas (por ejemplo, `node-pty` sin script postinstall autorizado en npm 11), el ciclo corta tras 2 intentos en lugar de entrar en bucle indefinido.
5. **Dependencia de LiteLLM local:**
   Tanto planner como executor apuntan a `http://127.0.0.1:4000/v1`. Si LiteLLM no responde `200` en `/health/liveliness`, el orquestador fallará al iniciar turnos.
