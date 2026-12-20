---
type: system
title: "Ingresos Pasivos por Ancho de Banda (PacketStream + EarnApp) y Monitoreo Remoto"
description: "Stack Docker Compose de compartición de ancho de banda, estado operativo y diseño de monitoreo remoto de contenedores y ganancias en el dashboard Next.js"
tags: [passive-income, packetstream, earnapp, docker, depin, monitoring, nextjs, cloud-relay]
created: 2026-12-19
updated: 2026-12-19
status: stable
stale_after: 2027-06-19
sources:
  - resource: passive-income/README.md
    title: README operativo del directorio passive-income
  - resource: passive-income/docker-compose.yml
    title: Definición de servicios
---

# Ingresos Pasivos por Ancho de Banda

> Guía operativa detallada (comandos, variables, diagnóstico): [passive-income/README.md](../../passive-income/README.md).

## 1. Estado actual (2026-12-19)

| Servicio | Imagen | Estado | RAM | Persistencia |
| :--- | :--- | :--- | :--- | :--- |
| `packetstream` | `packetstream/psclient:latest` | ✅ En ejecución, generando ingresos | 128 MB | Ninguna |
| `earnapp` | `fazalfarhan01/earnapp:lite` | ✅ En ejecución, generando ingresos | 128 MB | `./earnapp-data:/etc/earnapp` |
| `pawns` | `iproyal/pawns-cli:latest` | 💤 Comentado (opcional) | 128 MB | — |
| `myst` | `mysteriumnetwork/myst:latest` | 💤 Comentado; ver [mystnodes-deployment.md](../raw/mystnodes-deployment.md) | 256 MB | `./mysterium-data` |

- Credenciales en `passive-income/.env` (ignorado por Git): `DEVICE_NAME`, `PACKETSTREAM_CID`, `EARNAPP_UUID` (y `PAWNS_*` si se activa Pawns).
- `earnapp-data/` contiene la identidad del dispositivo y **no debe versionarse** (añadir al `.gitignore` si aparece como no rastreado).
- Regla Multi-ISP: cada IP residencial cuenta una sola vez; ver [dual-wan-and-repeater-network-topology.md](dual-wan-and-repeater-network-topology.md).

## 2. Hecho clave: no existe API oficial de ganancias

| Plataforma | Salud del contenedor | Ganancias |
| :--- | :--- | :--- |
| PacketStream | Docker (`docker inspect` / `docker stats`) | Sin API pública para "packeters"; el panel web usa llamadas internas con sesión. La API Reseller no aplica a quien vende ancho de banda. |
| EarnApp | Docker + `earnapp status` | Sin API pública; el panel usa cookies de sesión (`oauth-refresh-token`) y existen wrappers no oficiales. |

Consecuencia: el estado de los **contenedores** se puede monitorear de forma robusta y automática; las **ganancias** solo con métodos frágiles o manuales.

## 3. Arquitectura de monitoreo remoto

### 3.0 Implementación actual (Fase 1, 2026-12-19)

> [!IMPORTANT]
> El dashboard es un export estático (`output: 'export'`) en GitHub Pages: **no admite rutas `app/api/*/route.ts`** de Next.js. El endpoint se implementó en el Cloud Relay (FastAPI), consistente con el resto de la telemetría.

```text
telemetry-watcher (Docker, passive-income/watcher.py)
   └─ POST /api/metrics  (Authorization: Bearer METRICS_API_TOKEN) → Cloud Relay (RAM, 1 muestra por dispositivo)
                                                                      └─ GET /api/metrics (JWT) → TrafficPanel.tsx (refresco 10 s)
```

| Pieza | Archivo |
| :--- | :--- |
| Recolector (cada `INTERVAL_SEC`=60 s; estado vía `/containers/{n}/json`, tráfico RX/TX vía `/stats`) | `passive-income/watcher.py` |
| Servicio `telemetry-watcher` (`python:3.12-alpine`, 32 MB, `docker.sock` solo lectura) | `passive-income/docker-compose.yml` |
| Endpoints `POST/GET /api/metrics`, `DeviceMetricsStore` | `cloud-relay/app/main.py`, `cloud-relay/app/store.py` |
| Cliente `fetchContainerMetrics` | `dashboard/src/lib/api.ts` |
| Panel visual (RX/TX en MB, estado, "SIN SEÑAL" tras 5 min) | `dashboard/src/components/TrafficPanel.tsx` (insertado en `page.tsx`) |

Variables: `METRICS_API_URL`, `METRICS_API_TOKEN` (watcher, en `passive-income/.env`) y `METRICS_API_TOKEN` (relay; declarada en `render.yaml` con `generateValue`, **debe copiarse al `.env` del watcher**). Sin esa variable el relay responde 503 al ingerir.

Decisiones de seguridad frente al diseño inicial propuesto:
- `GET /api/metrics` exige JWT (el borrador era público).
- Comparación del token con `hmac.compare_digest`; carga validada con Pydantic y límite de 20 dispositivos.
- Aviso: montar `docker.sock` incluso como `:ro` otorga control efectivo de Docker al contenedor; usar solo imagen oficial y código propio montado en solo lectura.
- Los contadores RX/TX son acumulados desde el arranque del contenedor (se reinician al recrearlo). **Resuelto (2026-12-19):** el watcher calcula `rx_today`/`tx_today` por deltas (detecta recreación del contenedor cuando el contador baja), con día local `DAY_UTC_OFFSET_HOURS=-6` y estado persistido en `passive-income/watcher-state/state.json` (volumen, ignorado por Git). Primera muestra tras crear el estado = línea base (0 MB).

### 3.0.2 Decisión sobre ganancias (2026-12-19)

**Vía C elegida: solo tráfico.** No se automatizan saldos de PacketStream/EarnApp (sin API pública; evita tokens de sesión y riesgo de TOS). El tráfico compartido diario (`rx_today`/`tx_today`) actúa como indicador de actividad; los saldos se consultan en `packetstream.io/dashboard` y `earnapp.com/dashboard`. Las secciones 3.2 (vías A/B) quedan como referencia histórica.

**Prueba local (2026-12-19):** relay en `:8000` + `docker compose up -d telemetry-watcher` → `[OK 200]`, `GET /api/metrics` con JWT devolvió `packetstream` y `earnapp` en `running` con RX/TX; sin token → 401. `tsc --noEmit` sin errores. En producción falta redeploy del relay en Render y apuntar `METRICS_API_URL` a `https://xeon-nexus-cloud-relay.onrender.com/api/metrics`.

### 3.0.3 Persistencia histórica en Supabase (2026-12-19)

- **Proyecto Supabase:** `xeon-nexus-sentinel` (`rjnjdkkwsoxhgievxnjn`, `us-east-2`, Postgres 17.12).
- **Migraciones en Git:** `supabase/migrations/20261219160600_init_telemetry_aggregates.sql` y `supabase/migrations/20261219160643_revoke_rls_auto_enable_public_exec.sql`.
- **Tablas (solo agregados para caber en 500 MB Free):**
  - `public.container_traffic_daily` — PK `(day, device, container)`, índice `(device, day desc)`.
  - `public.server_telemetry_hourly` — PK `(hour_bucket, node_name)`, índice `(node_name, hour_bucket desc)`.
- **Seguridad:** RLS activo, `revoke all` para `public, anon, authenticated`, `grant select, insert, update` solo a `service_role`. Se revocó `EXECUTE` público sobre `public.rls_auto_enable()`. Security Advisor: `0 WARN`.
- **Integración Cloud Relay (`cloud-relay/app/supabase_client.py`):** cliente REST stdlib (sin `supabase-py`), throttling cada `SUPABASE_SYNC_INTERVAL_SEC` (default `300` s) y soporte para `sb_secret_...` (solo header `apikey`, sin `Authorization: Bearer`) y legacy JWT `service_role`. Variables requeridas en Render: `SUPABASE_URL`, `SUPABASE_SECRET_KEY` (o `SUPABASE_SERVICE_ROLE_KEY`).
- **Dashboard (`TrafficPanel.tsx`):** tabla compacta de últimos 7 días vía `GET /api/metrics/history?days=7` (refresco cada 5 min).

### 3.0.4 Optimización multi-nodo e integración MystNodes (A+B+C, 2026-12-19)

- **Multi-nodo + hidratación + `/api/snapshot` (A):** `TelemetryStore` almacena por `node_name` (máx. 20); Render hidrata últimos estados de `container_traffic_daily`, `myst_node_daily` y `server_telemetry_hourly` al iniciar; `GET /api/snapshot` consolida nodos + dispositivos + `online`/`age_seconds` en 1 sola llamada (con `GZipMiddleware` y `Cache-Control`). Se eliminó la plantilla ficticia de 24 GB / 8 cores.
- **MystNodes vía TequilAPI (B):** `watcher.py` consulta `MYST_API_URL` (`http://host.docker.internal:4050` con header `Host: 127.0.0.1:4050` para pasar la protección anti-DNS-rebinding de Mysterium, y Basic Auth opcional vía `MYST_AUTH_USER`/`MYST_AUTH_PASS`). Extrae salud, versión, uptime, servicios, `monitoring_status`, `earnings_total_myst`, `earnings_claimable_myst`, `earnings_30d_myst`, `sessions_count_30d` y bytes 30d **sin exponer nunca direcciones `0x` ni `channel_address`**. Persistido en `public.myst_node_daily` (`20261219163332_add_myst_node_daily.sql`, RLS solo `service_role`).
- **Intervalos optimizados (C):**
  - `watcher.py`: revisa estado local cada `30 s` (`CHECK_INTERVAL_SEC`), envía `POST` inmediato ante cambio de estado o cada `120 s` (`INTERVAL_SEC`).
  - `server/daemon/config.yaml` (AlmaLinux 9): `interval_seconds: 30` (baja de 17,280 → 2,880 POST/día).
  - Dashboard (`page.tsx` + `TrafficPanel.tsx`): 1 solo polling a `/api/snapshot` cada `20 s`, **pausado cuando `document.hidden`**, selector de nodo si hay > 1 nodo y refresco del histórico Supabase cada `5 min` solo en pestaña visible.

### 3.0.1 Diseño original (referencia)

Reutiliza el pipeline existente (ver [almalinux-daemon.md](almalinux-daemon.md), [cloud-relay-api.md](cloud-relay-api.md), [nextjs-dashboard.md](nextjs-dashboard.md)); no requiere servicios nuevos.

```text
[Host con Docker]                     [Cloud Relay]              [Dashboard Next.js]
 collector.py (daemon)  --POST-->  /api/telemetry   <--GET--  PassiveIncome.tsx
  + docker_status()     X-Server-Token  (RAM)         Bearer JWT   (GitHub Pages)
  + earnings.json (cache)
```

### 3.1 Fase 1 — Estado de contenedores (automático, recomendado)

1. En el host que ejecuta los contenedores, el daemon agrega un bloque `passive_income.containers` al payload existente, consultando Docker con timeout corto (≤ 5 s):
   - `docker inspect -f '{{.State.Status}} {{.State.Health}} {{.State.StartedAt}} {{.RestartCount}}' packetstream earnapp`
   - `docker stats --no-stream --format '{{json .}}' packetstream earnapp` (CPU %, RAM, red RX/TX).
2. El usuario del daemon requiere pertenecer al grupo `docker` (o acceso de solo lectura al socket); no montar `docker.sock` en contenedores públicos.
3. Si el daemon corre en AlmaLinux (HP ProLiant) y los contenedores en la laptop Windows/WSL2, ejecutar un segundo daemon/colector en la laptop con `node_name` distinto, o bien mover el stack al HP.

Esquema JSON propuesto (extensión compatible; el relay acepta cualquier `Dict`):

```json
{
  "passive_income": {
    "containers": [
      {"name": "packetstream", "status": "running", "restarts": 0,
       "cpu_percent": 0.4, "mem_mb": 38, "net_rx_mb": 1240, "net_tx_mb": 980, "uptime_s": 86400},
      {"name": "earnapp", "status": "running", "restarts": 0,
       "cpu_percent": 0.6, "mem_mb": 71, "net_rx_mb": 2100, "net_tx_mb": 1800, "uptime_s": 86400}
    ],
    "earnings": {
      "updated_at": "2026-12-19T15:00:00Z",
      "packetstream": {"balance_usd": 0.0, "source": "manual"},
      "earnapp": {"balance_usd": 0.0, "source": "manual"}
    }
  }
}
```

### 3.2 Fase 2 — Ganancias (elegir una vía)

| Vía | Fiabilidad | Riesgo | Notas |
| :--- | :--- | :--- | :--- |
| **A. Manual / semiautomática** (`earnings.json` actualizado por el usuario o por un script que lee el correo/panel) | Alta | Bajo | Recomendada para empezar; el daemon solo lee el archivo. |
| **B. Colector no oficial** (wrapper tipo `pyEarnapp` con token de sesión; scraping autenticado de PacketStream) | Baja (cambia sin aviso) | Medio: puede violar los TOS; el token de sesión equivale a una credencial | Ejecutar **solo en el servidor**, token en variable de entorno (`chmod 600`), nunca en el repo ni en el frontend; ejecución ≤ 1 vez/hora con timeout de 10 s. |
| **C. Alertas sin cifras** | Alta | Bajo | Mostrar solo salud del contenedor y tráfico compartido (GB) como proxy de ingresos. |

Los tokens de B nunca deben llegar al dashboard estático ni al Cloud Relay; el relay solo recibe cifras ya calculadas.

### 3.3 Persistencia del historial

El Cloud Relay guarda un buffer volátil de 100 muestras (`deque`), insuficiente para curvas diarias. Para el histórico de ganancias:

- Guardar en el host una instantánea diaria en JSONL (`passive-income/.metrics/earnings.jsonl`, ya cubierto por `.metrics/` en `.gitignore` si se ubica en la raíz del repo) y reenviar siempre el último valor al relay.
- Alternativa: exponer el histórico a través del daemon únicamente por Tailscale (ver [remote-admin-android-cloud-relay.md](remote-admin-android-cloud-relay.md)).

### 3.4 Dashboard Next.js

Añadir `dashboard/src/components/PassiveIncome.tsx` siguiendo el patrón de `MiningStatus.tsx`:

- Lee `GET /api/telemetry/latest` (ya autenticado con JWT vía `lib/api.ts`) y extrae `passive_income`.
- Tarjeta por servicio: estado (✅ running / ❌ exited), reinicios, CPU/RAM, tráfico RX/TX, saldo y hora de última actualización.
- Alerta visual si `status != running`, `restarts` aumenta o `earnings.updated_at` supera 48 h.
- Renderizar con tolerancia a ausencia del bloque (`passive_income` opcional) para no romper el panel actual.

### 3.5 Acceso directo sin código (alternativa inmediata)

- Paneles oficiales: `packetstream.io/dashboard` y `earnapp.com/dashboard` (desde el celular).
- Docker remoto por Tailscale + SSH: `docker ps`, `docker logs -f earnapp` (ver [remote-admin-setup-scripts.md](remote-admin-setup-scripts.md)).

## 4. Seguridad

- Cero secretos en Git: `.env`, `earnapp-data/` y cualquier token de sesión quedan fuera del VCS.
- Rotar el token de sesión si se usa la vía B y se sospecha filtración.
- Verificar los TOS de cada plataforma antes de automatizar el acceso al panel.

## 5. Siguientes pasos

1. Implementar `docker_status()` en `server/daemon/collector.py` (Fase 1).
2. Crear `PassiveIncome.tsx` y enlazarlo en `dashboard/src/app/page.tsx`.
3. Decidir vía A, B o C para ganancias y registrar la decisión en `wiki/log.md`.
