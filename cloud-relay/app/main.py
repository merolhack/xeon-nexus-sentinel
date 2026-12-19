"""
API Gateway Cloud Relay para Xeon-Sentinel.
Provee endpoints de ingestión, snapshot multi-nodo, consulta protegida y autenticación.
"""

from contextlib import asynccontextmanager
from datetime import datetime, timezone
import hmac
import os
from typing import Any, Dict, Optional

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Response, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from pydantic import BaseModel

from app.auth import (
    SERVER_INGEST_TOKEN,
    create_access_token,
    get_current_user,
    verify_admin_credentials,
)
from app.store import metrics_store, store
from app.supabase_client import supabase_client

NODE_ONLINE_MAX_AGE_SEC = int(os.environ.get("NODE_ONLINE_MAX_AGE_SEC", "120"))
DEVICE_ONLINE_MAX_AGE_SEC = int(os.environ.get("DEVICE_ONLINE_MAX_AGE_SEC", "360"))


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Hidrata últimos estados desde Supabase al arrancar (no bloquea si falla)."""
    try:
        counts = supabase_client.hydrate_latest(store, metrics_store)
        if counts["devices"] or counts["nodes"]:
            print(f"[STARTUP] hidratado desde Supabase: {counts}")
    except Exception:
        pass
    yield


app = FastAPI(
    title="Xeon-Nexus Cloud Relay",
    version="1.2.0",
    description="Microservicio REST intermediario para ingestión multi-nodo y distribución a Next.js",
    lifespan=lifespan,
)

app.add_middleware(GZipMiddleware, minimum_size=500)

ALLOWED_ORIGINS = [
    "https://merolhack.github.io",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _decorate_online(entry: Dict[str, Any], max_age_sec: int) -> Dict[str, Any]:
    out = dict(entry)
    received_at = out.get("received_at")
    age_s: Optional[int] = None
    online = False
    if isinstance(received_at, str) and received_at:
        try:
            dt = datetime.fromisoformat(received_at.replace("Z", "+00:00"))
            age_s = max(int((datetime.now(timezone.utc) - dt).total_seconds()), 0)
            online = age_s <= max_age_sec and not out.get("hydrated", False)
        except Exception:
            pass
    out["age_seconds"] = age_s
    out["online"] = online
    return out


class LoginRequest(BaseModel):
    username: str
    password_hash: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in_hours: int = 24


class ContainerMetric(BaseModel):
    status: str = "unknown"
    rx_bytes: int = 0
    tx_bytes: int = 0
    rx_today: int = 0
    tx_today: int = 0


class MystNodeMetric(BaseModel):
    status: str = "offline"
    version: Optional[str] = None
    uptime: Optional[str] = None
    uptime_s: int = 0
    monitoring_status: Optional[str] = None
    services_running: int = 0
    services_total: int = 0
    authenticated: bool = False
    earnings_total_myst: Optional[float] = None
    earnings_claimable_myst: Optional[float] = None
    earnings_30d_myst: Optional[float] = None
    sessions_count_30d: Optional[int] = None
    bytes_received_30d: Optional[int] = None
    bytes_sent_30d: Optional[int] = None


class DeviceMetrics(BaseModel):
    device: str
    timestamp: int = 0
    containers: Dict[str, ContainerMetric] = {}
    myst: Optional[MystNodeMetric] = None


@app.get("/")
def root():
    """Ruta raíz de bienvenida para evitar 404 en chequeos HTTP de Render."""
    return {
        "status": "online",
        "service": "xeon-nexus-cloud-relay",
        "health": "/api/health",
        "docs": "/docs",
    }


@app.get("/api/health")
def health_check():
    """Health check liviano para keep-alive en Render."""
    return {
        "status": "healthy",
        "service": "xeon-nexus-cloud-relay",
        "buffered_samples": store.count(),
        "nodes_tracked": len(store.get_by_node()),
        "devices_tracked": len(metrics_store.all()),
        "supabase_enabled": supabase_client.is_enabled(),
    }


@app.post("/api/auth/login", response_model=LoginResponse)
def login(creds: LoginRequest):
    """Valida el hash SHA-256 de la contraseña y retorna un JWT."""
    if not verify_admin_credentials(creds.username, creds.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales incorrectas",
        )
    token = create_access_token(data={"sub": creds.username})
    return LoginResponse(access_token=token)


@app.post("/api/telemetry")
def ingest_telemetry(payload: Dict[str, Any], x_server_token: str = Header(None)):
    """Ingestión de telemetría enviada por daemons (AlmaLinux / Windows)."""
    expected_token = os.environ.get("SERVER_INGEST_TOKEN", SERVER_INGEST_TOKEN)
    if not x_server_token or not hmac.compare_digest(x_server_token.encode(), expected_token.encode()):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Token de servidor inválido o ausente en X-Server-Token",
        )
    store.add(payload)
    persisted = supabase_client.record_server_telemetry(payload)
    return {"status": "accepted", "buffered": store.count(), "persisted": persisted}


def _empty_telemetry() -> Dict[str, Any]:
    return {
        "node_name": None,
        "timestamp": None,
        "received_at": None,
        "online": False,
        "age_seconds": None,
        "cpu": {"percent": 0.0, "cores_count": 0},
        "memory": {"total_mb": 0, "used_mb": 0, "free_mb": 0, "percent": 0.0},
        "temperatures": [],
        "ai": {"active": False, "status": "offline", "model": None, "tok_s": 0.0, "ttft_ms": 0},
        "mining": {"active": False, "status": "offline", "hashrate": 0.0, "threads": 0, "accepted": 0},
        "network": {"cockpit_port": 9090, "ilo_status": "unknown"},
    }


@app.get("/api/telemetry/latest")
def get_latest_telemetry(response: Response, _: str = Depends(get_current_user)):
    """Obtiene la instantánea más reciente de telemetría (Ruta protegida)."""
    response.headers["Cache-Control"] = "no-store"
    latest = store.get_latest()
    if not latest:
        return _empty_telemetry()
    return _decorate_online(latest, NODE_ONLINE_MAX_AGE_SEC)


@app.get("/api/snapshot")
def get_snapshot(response: Response, _: str = Depends(get_current_user)):
    """Snapshot consolidado multi-nodo en una sola petición (Ruta protegida con JWT)."""
    response.headers["Cache-Control"] = "no-store"
    latest = store.get_latest()
    nodes = {
        name: _decorate_online(data, NODE_ONLINE_MAX_AGE_SEC)
        for name, data in store.get_by_node().items()
    }
    devices = {
        name: _decorate_online(data, DEVICE_ONLINE_MAX_AGE_SEC)
        for name, data in metrics_store.all().items()
    }
    return {
        "server_time": datetime.now(timezone.utc).isoformat(),
        "supabase_enabled": supabase_client.is_enabled(),
        "telemetry_latest": _decorate_online(latest, NODE_ONLINE_MAX_AGE_SEC) if latest else _empty_telemetry(),
        "telemetry_by_node": nodes,
        "metrics_by_device": devices,
    }


@app.post("/api/metrics")
def ingest_metrics(
    payload: DeviceMetrics,
    authorization: str = Header(None),
):
    """Ingestión de tráfico de contenedores y MystNodes (telemetry-watcher)."""
    expected = os.environ.get("METRICS_API_TOKEN")
    if not expected:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="METRICS_API_TOKEN no configurado en el relay",
        )
    supplied = authorization[7:] if authorization and authorization.startswith("Bearer ") else ""
    if not hmac.compare_digest(supplied.encode(), expected.encode()):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")
    device = payload.device[:64]
    data = payload.model_dump()
    try:
        metrics_store.set(device, data)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail=str(exc))
    persisted_c = supabase_client.sync_container_metrics(device, payload.timestamp, data["containers"])
    persisted_m = supabase_client.sync_myst_metrics(device, payload.timestamp, data.get("myst"))
    return {"ok": True, "persisted": bool(persisted_c or persisted_m)}


@app.get("/api/metrics")
def get_metrics(response: Response, _: str = Depends(get_current_user)):
    """Última métrica por dispositivo (Ruta protegida con JWT)."""
    response.headers["Cache-Control"] = "no-store"
    return {
        name: _decorate_online(data, DEVICE_ONLINE_MAX_AGE_SEC)
        for name, data in metrics_store.all().items()
    }


@app.get("/api/metrics/history")
def get_metrics_history(
    response: Response,
    days: int = Query(default=30, ge=1, le=365),
    device: Optional[str] = Query(default=None, max_length=64),
    _: str = Depends(get_current_user),
):
    """Histórico diario de tráfico de contenedores desde Supabase (JWT)."""
    response.headers["Cache-Control"] = "private, max-age=60"
    if not supabase_client.is_enabled():
        return {"enabled": False, "days": days, "history": []}
    try:
        rows = supabase_client.get_container_history(days=days, device=device)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Error al consultar el histórico en Supabase",
        )
    return {"enabled": True, "days": days, "history": rows}


@app.get("/api/myst/history")
def get_myst_history(
    response: Response,
    days: int = Query(default=30, ge=1, le=365),
    device: Optional[str] = Query(default=None, max_length=64),
    _: str = Depends(get_current_user),
):
    """Histórico diario de MystNodes desde Supabase (JWT)."""
    response.headers["Cache-Control"] = "private, max-age=60"
    if not supabase_client.is_enabled():
        return {"enabled": False, "days": days, "history": []}
    try:
        rows = supabase_client.get_myst_history(days=days, device=device)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Error al consultar el histórico de MystNodes en Supabase",
        )
    return {"enabled": True, "days": days, "history": rows}


@app.get("/api/telemetry/hourly")
def get_server_hourly_history(
    response: Response,
    hours: int = Query(default=168, ge=1, le=24 * 90),
    node_name: Optional[str] = Query(default=None, max_length=64),
    _: str = Depends(get_current_user),
):
    """Histórico horario de telemetría del servidor desde Supabase (JWT)."""
    response.headers["Cache-Control"] = "private, max-age=60"
    if not supabase_client.is_enabled():
        return {"enabled": False, "hours": hours, "history": []}
    try:
        rows = supabase_client.get_server_history(hours=hours, node_name=node_name)
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Error al consultar la telemetría horaria en Supabase",
        )
    return {"enabled": True, "hours": hours, "history": rows}


@app.get("/api/telemetry/history")
def get_telemetry_history(_: str = Depends(get_current_user)):
    """Obtiene las últimas 100 muestras de telemetría (Ruta protegida)."""
    return {"history": store.get_history()}
