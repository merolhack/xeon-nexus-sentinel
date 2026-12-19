---
type: synthesis
title: "Evolución de Telemetría, Indicadores de Mejora e Integración con DeepSeek Harness"
description: "Comparativa antes/después del ecosistema Xeon-Nexus-Sentinel (colectores, relay, Supabase, dashboard) y contrato de interoperabilidad para consumidores externos como DeepSeek harness (dsh)"
tags: [synthesis, telemetry, metrics, supabase, mystnodes, deepseek-harness, dsh, performance, kpi]
created: 2026-12-19
updated: 2026-12-19
status: stable
stale_after: 2027-06-19
sources:
  - resource: cloud-relay/app/main.py
    title: Cloud Relay API v1.2.0
  - resource: passive-income/watcher.py
    title: Colector unificado Docker + MystNodes TequilAPI
  - resource: wiki/systems/passive-income-bandwidth-sharing.md
    title: Stack passive-income y persistencia Supabase
  - resource: wiki/runbooks/dsh-litellm-multi-provider.md
    title: Runbook LiteLLM multi-provider para DeepSeek harness
---

# Evolución de Telemetría, Indicadores e Integración con Consumidores Externos

Síntesis modular para medir cómo ha mejorado la observabilidad de **Xeon-Nexus-Sentinel** y definir cómo compartir métricas con consumidores externos como **DeepSeek harness (`dsh`)**.

> Detalles operativos por componente:
> - Colector Docker/MystNodes: [passive-income-bandwidth-sharing.md](../systems/passive-income-bandwidth-sharing.md) y [passive-income/README.md](../../passive-income/README.md)
> - API Relay: [cloud-relay-api.md](../systems/cloud-relay-api.md)
> - Dashboard: [nextjs-dashboard.md](../systems/nextjs-dashboard.md)
> - Daemon AlmaLinux 9: [almalinux-daemon.md](../systems/almalinux-daemon.md)
> - Configuración de inferencia en `dsh`: [dsh-litellm-multi-provider.md](../runbooks/dsh-litellm-multi-provider.md)

---

## 1. Evolución de arquitectura e indicadores (Antes → Después)

| Dimensión | Estado inicial (2026-12-19 AM) | Estado actual (`904b60e`) | Mejora medible |
| :--- | :--- | :--- | :--- |
| **Ingesta daemon AlmaLinux (`collector.py`)** | `POST /api/telemetry` cada `5 s` | `interval_seconds: 30` | **17,280 → 2,880 POST/día (-83%)** |
| **Ingesta `telemetry-watcher` (`watcher.py`)** | Sin watcher; luego `60 s` fijo | Chequeo local `30 s`; `POST` cada `120 s` o inmediato en `status_changed` | **1,440 → 720 POST/día (-50%)** y alerta de caída en **≤ 30 s** |
| **Polling del dashboard (por pestaña)** | `5 s` (`/telemetry/latest`) + `10 s` (`/metrics`) siempre activos | **1 sola llamada** `GET /api/snapshot` cada `20 s`, pausada si `document.hidden` | **~18 req/min → 3 req/min (-83%)**; **0 req/min** en segundo plano |
| **Modelo multi-nodo (`TelemetryStore`)** | Un solo `_latest` global + plantilla falsa (`24 GB RAM / 8 cores`) | Mapa por `node_name` (máx. 20) + `online`/`age_seconds` real | Sin sobreescritura entre Windows 11 y AlmaLinux 9 |
| **Cobertura de servicios pasivos** | Sin monitoreo | `packetstream`, `earnapp` (deltas diarios persistentes) + `mystnodes` (TequilAPI `4050`, salud + MYST + sesiones 30d) | **0 → 3 plataformas** en un único POST |
| **Persistencia e históricos** | RAM volátil en Render (~8 min) | Supabase Postgres 17.12 (3 tablas de agregados, RLS solo `service_role`) + hidratación al arrancar | **0 min → histórico persistente** (365+ días en Free tier 500 MB) |
| **Dependencias añadidas** | — | Solo Python stdlib (`urllib`, `gzip` nativo en FastAPI) y React/Tailwind existentes | **0 paquetes nuevos**; RAM del relay < 70 MB |
| **Seguridad** | Riesgo de plantilla/borrador público en `route.ts` | `GET` con JWT, `hmac.compare_digest`, `sb_secret_...` solo en header `apikey`, `0` direcciones `0x` enviadas, `0 WARN` en Security Advisor | Superficie mínima verificada |

---

## 2. Línea base verificada en producción (2026-12-19 16:38 UTC)

| Indicador | Valor de referencia |
| :--- | :--- |
| Commit desplegado | `904b60e` (Render + GitHub Pages `1m3s` `success`) |
| `GET /api/health` | `healthy`, `supabase_enabled: true`, `devices_tracked: 1` hidratado al arrancar |
| `packetstream` (RX / TX hoy) | `866,035` / `937,246` bytes (`running`) |
| `earnapp` (RX / TX hoy) | `9,270,980` / `8,373,456` bytes (`running`) |
| `mystnodes` (`v1.42.0`, `running`) | uptime `378,399 s` (~4d 9h), servicios `5/5`, `15.118694 MYST` total, `3.959776` reclamable, `+11.166872` (30d), `130` sesiones |
| Migraciones Supabase (`schema_migrations`) | 3 exactas (`20261219160600`, `20261219160643`, `20261219163332`) |
| Codebase Memory | `2,241` nodos, `3,819` aristas |

### Progreso de obtención de métricas (hitos)
1. **Docker nativo + `state.json`:** paso de contadores acumulados volátiles a deltas diarios (`rx_today`/`tx_today`) con detección de recreación del contenedor y zona `UTC-6`.
2. **TequilAPI local de MystNodes:** hallazgo de `http://host.docker.internal:4050` accesible desde Docker enviando `Host: 127.0.0.1:4050` (anti-DNS-rebinding), obteniendo ganancias reales en **~0.27 s** sin scraping ni navegador.
3. **Hidratación en arranque:** ante reinicio de Render, el relay precarga el último estado desde Supabase para que el dashboard nunca quede vacío.

---

## 3. Contrato para enviar/exponer métricas a DeepSeek harness (`dsh`) y otros servicios

Los servicios externos (incluyendo **DeepSeek harness / `dsh`**, scripts de auditoría, alertas o futuros MCPs) **NO deben conectarse directo a Supabase ni recibir `SUPABASE_SECRET_KEY` / `METRICS_API_TOKEN`**. El único punto de lectura autorizado es el **Cloud Relay**.

### 3.1 Canal de lectura recomendado (pull autenticado)

```text
[DeepSeek harness (dsh) / Agente / Script]
   ├─ 1. POST https://xeon-nexus-cloud-relay.onrender.com/api/auth/login  → JWT (24h)
   ├─ 2. GET  /api/snapshot                 (estado en vivo multi-nodo + myst + contenedores)
   ├─ 3. GET  /api/metrics/history?days=7   (tráfico diario PacketStream / EarnApp)
   ├─ 4. GET  /api/myst/history?days=30     (evolución MYST, sesiones, tráfico 30d)
   └─ 5. GET  /api/telemetry/hourly?hours=168 (CPU, RAM, temp, IA vs minería)
```

### 3.2 Garantías del contrato JSON para agentes/LLMs
- **Compacto y cacheable:** respuestas gzipped (`≥ 500 B`); `Cache-Control: no-store` en `/api/snapshot` y `private, max-age=60` en históricos.
- **Sin datos sensibles:** nunca incluye direcciones `0x`, `channel_address`, `hermes_id`, `.env` ni tokens de sesión.
- **Semántica clara de disponibilidad:** cada nodo y dispositivo expone `online` (`bool`), `age_seconds` (`int | null`) y `hydrated` (`bool`), evitando que un agente alucine que un nodo apagado (ej. AlmaLinux 9) está activo.

### 3.3 Reglas operativas al consumir desde `dsh`
- Usar timeout explícito corto (`≤ 10 s`) y respetar el enfriamiento de Render Free (si ambos nodos estuvieran apagados, la primera petición puede tardar ~50 s).
- Cachear el JWT en memoria mientras no expire (no hacer login en cada llamada).
- Frecuencia recomendada para contexto agéntico: **bajo demanda** o `≤ 1` consulta cada `5 min` (suficiente para resúmenes y diagnóstico sin consumir egress).

### 3.4 Evolución futura (push / MCP)
1. **Tool MCP de solo lectura (`get_xeon_snapshot`):** envolver `/api/snapshot` para que `dsh` o Antigravity consulten el estado real del servidor e ingresos pasivos en una sola tool call.
2. **Webhook por transición de estado (`status_changed`):** reutilizar el disparador inmediato ya implementado en `watcher.py` para notificar caídas (`running → exited/offline`) a Telegram/Discord o a una cola de tareas de `dsh`.
3. **KPIs analíticos derivados (script sobre Supabase / API):**
   - `MYST / GB` diario en MystNodes (`delta earnings_total_myst / delta bytes`).
   - Tasa de disponibilidad real por dispositivo y por servicio (% de horas en `running`).
   - Alerta cuando `mystnodes.monitoring_status != "success"` durante > 24 h.
   - Relación `% tiempo IA activa` vs `% tiempo minería pausada` cuando AlmaLinux 9 esté en línea.
