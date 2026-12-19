# passive-income 💸🐳

Stack ligero de Docker Compose para compartir ancho de banda sobrante (ingresos pasivos) dentro del ecosistema **Xeon-Nexus-Sentinel**. Puede ejecutarse en la estación Windows 11 / WSL2 o en el servidor HP ProLiant ML150 G6 (AlmaLinux 9).

---

## 📁 Contenido del directorio

| Archivo | Descripción |
| :--- | :--- |
| `docker-compose.yml` | Definición de servicios (PacketStream activo; Pawns, EarnApp y MystNodes comentados/opcionales). |
| `.env` | Variables y credenciales locales (incluye `METRICS_API_URL` y `METRICS_API_TOKEN`). **Ignorado por Git; nunca se versiona.** |
| `watcher.py` | Recolector de métricas de contenedores (servicio `telemetry-watcher`). |
| `test_pawns.py` | Script de diagnóstico de credenciales de Pawns.app (solo biblioteca estándar de Python 3). |

---

## 🧩 Servicios

| Servicio | Imagen | Estado | RAM | Variables | Notas |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `packetstream` | `packetstream/psclient:latest` | ✅ Activo (generando ingresos) | 128 MB | `PACKETSTREAM_CID` | Contenedor `packetstream`, `restart: unless-stopped`. |
| `earnapp` | `fazalfarhan01/earnapp:lite` | ✅ Activo (generando ingresos) | 128 MB | `EARNAPP_UUID` | Persiste identidad en `./earnapp-data:/etc/earnapp` (no versionar). |
| `pawns` | `iproyal/pawns-cli:latest` | 💤 Comentado | 128 MB | `PAWNS_EMAIL`, `PAWNS_PASSWORD`, `DEVICE_NAME` | Contenedor `pawns-app`; usa `-accept-tos`. |
| `myst` | `mysteriumnetwork/myst:latest` | 💤 Comentado | 256 MB | — | Pensado para el HP ProLiant. Panel web en el puerto `4449`, volumen `./mysterium-data`, `cap_add: NET_ADMIN`. Ver [mystnodes-deployment.md](../wiki/raw/mystnodes-deployment.md). |

Todos los servicios usan rotación de logs `json-file` (`max-size: 10m`, `max-file: 2`) para no saturar el disco.

Para habilitar un servicio opcional: descoméntalo en `docker-compose.yml`, define sus variables en `.env` y ejecuta `docker compose up -d`.

---

## 🔐 Variables de entorno (`.env`)

Plantilla con valores de ejemplo (reemplázalos localmente):

```dotenv
DEVICE_NAME=<TU_DEVICE_NAME>
PACKETSTREAM_CID=<TU_PACKETSTREAM_CID>
PAWNS_EMAIL=<TU_EMAIL_PAWNS>
PAWNS_PASSWORD=<TU_PASSWORD_PAWNS>
EARNAPP_UUID=<TU_EARNAPP_UUID>
```

| Variable | Uso |
| :--- | :--- |
| `DEVICE_NAME` | Nombre identificador del equipo (cámbialo a `hp-proliant` al desplegar en el servidor). |
| `PACKETSTREAM_CID` | CID de PacketStream (packetstream.io → Download → Docker). |
| `PAWNS_EMAIL` / `PAWNS_PASSWORD` | Credenciales de Pawns.app. |
| `EARNAPP_UUID` | UUID del dispositivo en EarnApp (opcional). |

> [!WARNING]
> Nunca subas credenciales reales al repositorio (política de Cero Secretos). En Linux restringe permisos: `chmod 600 .env`.

---

## 🚀 Uso

```bash
cd passive-income
docker compose up -d                      # levantar servicios activos
docker compose ps                         # estado
docker compose logs -f packetstream       # logs
docker compose pull && docker compose up -d   # actualizar imágenes
docker compose down                       # detener
```

---

## 🔎 Diagnóstico de Pawns.app (`test_pawns.py`)

Lee `PAWNS_EMAIL` y `PAWNS_PASSWORD` desde `.env` y hace un `POST` (timeout 15 s) a `https://api.pawns.app/api/v1/users/tokens` para validar las credenciales.

```bash
python3 test_pawns.py
```

> [!CAUTION]
> Imprime los primeros 500 caracteres de la respuesta, que pueden incluir un token si el login es exitoso. No pegues esa salida en logs públicos ni commits.

---

## 📡 Monitoreo remoto (Next.js)

Resumen (diseño completo en [passive-income-bandwidth-sharing.md](../wiki/systems/passive-income-bandwidth-sharing.md)):

- **Contenedores + MystNodes (activo):** `telemetry-watcher` (`watcher.py`) revisa cada `30 s` el estado y tráfico RX/TX de `packetstream` y `earnapp` (vía `docker.sock`) y las métricas de **MystNodes** (vía TequilAPI `http://host.docker.internal:4050` con header `Host: 127.0.0.1:4050`, sin exponer nunca direcciones `0x`). Envía `POST /api/metrics` al Cloud Relay cada `120 s` o de inmediato si cambia el estado. El dashboard lee `GET /api/snapshot` cada `20 s` (solo con pestaña visible) y muestra tarjetas + histórico de 7 días desde Supabase (`container_traffic_daily` y `myst_node_daily`).
- **Ganancias:** decisión vigente: **solo tráfico**. El panel muestra el tráfico compartido de hoy (`rx_today`/`tx_today`) como indicador de actividad; los saldos se consultan en `packetstream.io/dashboard` y `earnapp.com/dashboard` (ni PacketStream ni EarnApp ofrecen API pública de saldo).
- **Sin código:** paneles `packetstream.io/dashboard` y `earnapp.com/dashboard`, o `docker logs -f earnapp` por SSH/Tailscale.

---

## 📌 Notas operativas

- Límites de memoria (128–256 MB) y rotación de logs pensados para no impactar el servidor (7.5 GiB de RAM útil).
- Ejecuta el script desde este directorio: busca `.env` en la ruta relativa actual.
