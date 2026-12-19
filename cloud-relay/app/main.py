"""
API Gateway Cloud Relay para Xeon-Sentinel.
Provee endpoints de ingestión, consulta protegida y autenticación.
"""

import os
import hmac
from typing import Dict, Any, List, Optional
from fastapi import FastAPI, Depends, HTTPException, Header, Query, status
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from app.store import store, metrics_store
from app.supabase_client import supabase_client
from app.auth import (
    create_access_token,
    verify_admin_credentials,
    get_current_user,
    SERVER_INGEST_TOKEN
)

app = FastAPI(
    title="Xeon-Nexus Cloud Relay",
    version="1.0.0",
    description="Microservicio REST intermediario para ingestión de telemetría y distribución a Next.js"
)

# Configurar CORS para permitir peticiones desde GitHub Pages y entorno de desarrollo
ALLOWED_ORIGINS = [
    "https://merolhack.github.io",
    "http://localhost:3000",
    "http://127.0.0.1:3000"
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class LoginRequest(BaseModel):
    username: str
    password_hash: str


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in_hours: int = 24


@app.get("/")
def root():
    """Ruta raíz de bienvenida para evitar 404 en chequeos HTTP de Render."""
    return {
        "status": "online",
        "service": "xeon-nexus-cloud-relay",
        "health": "/api/health",
        "docs": "/docs"
    }


@app.get("/api/health")
def health_check():
    """Health check liviano para keep-alive en Koyeb/Zeabur/Render."""
    return {
        "status": "healthy",
        "service": "xeon-nexus-cloud-relay",
        "buffered_samples": store.count(),
        "supabase_enabled": supabase_client.is_enabled(),
    }


@app.post("/api/auth/login", response_model=LoginResponse)
def login(creds: LoginRequest):
    """Valida el hash SHA-256 de la contraseña y retorna un JWT."""
    if not verify_admin_credentials(creds.username, creds.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales incorrectas"
        )
    token = create_access_token(data={"sub": creds.username})
    return LoginResponse(access_token=token)


@app.post("/api/telemetry")
def ingest_telemetry(payload: Dict[str, Any], x_server_token: str = Header(None)):
    """Ingestión de telemetría enviada por el daemon de AlmaLinux."""
    expected_token = os.environ.get("SERVER_INGEST_TOKEN", SERVER_INGEST_TOKEN)
    if not x_server_token or x_server_token != expected_token:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Token de servidor inválido o ausente en X-Server-Token"
        )
    store.add(payload)
    persisted = supabase_client.record_server_telemetry(payload)
    return {"status": "accepted", "buffered": store.count(), "persisted": persisted}


@app.get("/api/telemetry/latest")
def get_latest_telemetry(_: str = Depends(get_current_user)):
    """Obtiene la instantánea más reciente de telemetría (Ruta protegida)."""
    latest = store.get_latest()
    if not latest:
        # Si aún no hay muestras en memoria, retorna una plantilla de bienvenida
        return {
            "node_name": "hp-proliant-ml150-g6",
            "timestamp": "2026-11-22T00:00:00Z",
            "cpu": {"percent": 0.0, "cores_count": 8},
            "memory": {"total_mb": 24576, "used_mb": 4096, "free_mb": 20480, "percent": 16.6},
            "temperatures": [{"label": "CPU Package", "celsius": 42.0}],
            "ai": {"active": False, "status": "idle", "model": None, "tok_s": 0.0, "ttft_ms": 0},
            "mining": {"active": False, "status": "standby", "hashrate": 0.0, "threads": 4, "accepted": 0},
            "network": {"cockpit_port": 9090, "ilo_status": "standby-ok"}
        }
    return latest


class ContainerMetric(BaseModel):
    status: str = "unknown"
    rx_bytes: int = 0
    tx_bytes: int = 0
    rx_today: int = 0
    tx_today: int = 0


class DeviceMetrics(BaseModel):
    device: str
    timestamp: int = 0
    containers: Dict[str, ContainerMetric] = {}


@app.post("/api/metrics")
def ingest_metrics(
    payload: DeviceMetrics,
    authorization: str = Header(None),
):
    """Ingestión de tráfico de contenedores (telemetry-watcher). Bearer METRICS_API_TOKEN."""
    expected = os.environ.get("METRICS_API_TOKEN")
    if not expected:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="METRICS_API_TOKEN no configurado en el relay"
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
    persisted = supabase_client.sync_container_metrics(device, payload.timestamp, data["containers"])
    return {"ok": True, "persisted": persisted}


@app.get("/api/metrics")
def get_metrics(_: str = Depends(get_current_user)):
    """Última métrica por dispositivo (Ruta protegida con JWT)."""
    return metrics_store.all()


@app.get("/api/metrics/history")
def get_metrics_history(
    days: int = Query(default=30, ge=1, le=365),
    device: Optional[str] = Query(default=None, max_length=64),
    _: str = Depends(get_current_user),
):
    """Histórico diario de tráfico de contenedores desde Supabase (Ruta protegida con JWT)."""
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


@app.get("/api/telemetry/hourly")
def get_server_hourly_history(
    hours: int = Query(default=168, ge=1, le=24 * 90),
    node_name: Optional[str] = Query(default=None, max_length=64),
    _: str = Depends(get_current_user),
):
    """Histórico horario de telemetría del servidor desde Supabase (Ruta protegida con JWT)."""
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
