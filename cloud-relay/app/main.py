"""
API Gateway Cloud Relay para Xeon-Sentinel.
Provee endpoints de ingestión, snapshot multi-nodo, consulta protegida y autenticación.
"""

from contextlib import asynccontextmanager
from datetime import datetime, timezone
import hmac
import os
from typing import Any, Dict, List, Optional

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Response, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from pydantic import BaseModel, Field

from app.auth import (
    SERVER_INGEST_TOKEN,
    create_access_token,
    get_current_user,
    verify_admin_credentials,
)
from app.store import agent_runs_store, ai_usage_store, metrics_store, store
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


class LlmUsageBucket(BaseModel):
    hour_bucket: str = Field(min_length=10, max_length=40)
    alias: str = Field(min_length=1, max_length=96)
    requests: int = Field(default=0, ge=0)
    ok_count: int = Field(default=0, ge=0)
    error_count: int = Field(default=0, ge=0)
    count_429: int = Field(default=0, ge=0)
    prompt_tokens: int = Field(default=0, ge=0)
    cached_tokens: int = Field(default=0, ge=0)
    completion_tokens: int = Field(default=0, ge=0)
    p50_latency_ms: int = Field(default=0, ge=0)
    p95_latency_ms: int = Field(default=0, ge=0)


class LlmUsagePayload(BaseModel):
    buckets: List[LlmUsageBucket] = Field(default_factory=list, max_length=100)


def _require_metrics_bearer(authorization: Optional[str]) -> None:
    expected = os.environ.get("METRICS_API_TOKEN")
    if not expected:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="METRICS_API_TOKEN no configurado en el relay",
        )
    supplied = authorization[7:] if authorization and authorization.startswith("Bearer ") else ""
    if not hmac.compare_digest(supplied.encode(), expected.encode()):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized")


def _summarize_ai_buckets(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    totals = {
        "requests": 0,
        "ok_count": 0,
        "error_count": 0,
        "count_429": 0,
        "prompt_tokens": 0,
        "cached_tokens": 0,
        "completion_tokens": 0,
        "cache_hit_pct": 0.0,
    }
    by_alias: Dict[str, Dict[str, Any]] = {}
    for r in rows:
        alias = str(r.get("alias") or "unknown")
        req = int(r.get("requests") or 0)
        ok_c = int(r.get("ok_count") or 0)
        err_c = int(r.get("error_count") or 0)
        c429 = int(r.get("count_429") or 0)
        ptok = int(r.get("prompt_tokens") or 0)
        ctok = int(r.get("cached_tokens") or 0)
        otok = int(r.get("completion_tokens") or 0)
        p50 = int(r.get("p50_latency_ms") or 0)
        p95 = int(r.get("p95_latency_ms") or 0)

        totals["requests"] += req
        totals["ok_count"] += ok_c
        totals["error_count"] += err_c
        totals["count_429"] += c429
        totals["prompt_tokens"] += ptok
        totals["cached_tokens"] += ctok
        totals["completion_tokens"] += otok

        agg = by_alias.setdefault(
            alias,
            {
                "alias": alias,
                "requests": 0,
                "ok_count": 0,
                "error_count": 0,
                "count_429": 0,
                "prompt_tokens": 0,
                "cached_tokens": 0,
                "completion_tokens": 0,
                "cache_hit_pct": 0.0,
                "p50_latency_ms": 0,
                "p95_latency_ms": 0,
            },
        )
        agg["requests"] += req
        agg["ok_count"] += ok_c
        agg["error_count"] += err_c
        agg["count_429"] += c429
        agg["prompt_tokens"] += ptok
        agg["cached_tokens"] += ctok
        agg["completion_tokens"] += otok
        agg["p50_latency_ms"] = max(agg["p50_latency_ms"], p50)
        agg["p95_latency_ms"] = max(agg["p95_latency_ms"], p95)

    if totals["prompt_tokens"] > 0:
        totals["cache_hit_pct"] = round(
            (totals["cached_tokens"] / totals["prompt_tokens"]) * 100.0, 1
        )
    alias_list: List[Dict[str, Any]] = []
    for agg in by_alias.values():
        if agg["prompt_tokens"] > 0:
            agg["cache_hit_pct"] = round(
                (agg["cached_tokens"] / agg["prompt_tokens"]) * 100.0, 1
            )
        alias_list.append(agg)
    alias_list.sort(key=lambda x: x["requests"], reverse=True)
    return {"totals": totals, "by_alias": alias_list}


@app.post("/api/ai/usage")
def ingest_ai_usage(
    payload: LlmUsagePayload,
    authorization: str = Header(None),
):
    """Ingestión de agregados horarios de LiteLLM (sin prompts ni secretos)."""
    _require_metrics_bearer(authorization)
    rows = [b.model_dump() for b in payload.buckets]
    for row in rows:
        ai_usage_store.upsert(row)
    persisted = supabase_client.sync_llm_usage(rows)
    return {"ok": True, "buckets": len(rows), "persisted": persisted}


@app.get("/api/ai/summary")
def get_ai_summary(
    response: Response,
    hours: int = Query(default=24, ge=1, le=24 * 90),
    alias: Optional[str] = Query(default=None, max_length=96),
    _: str = Depends(get_current_user),
):
    """Resumen agregado de llamadas LLM por alias (Supabase o memoria)."""
    response.headers["Cache-Control"] = "private, max-age=30"
    source = "memory"
    rows: List[Dict[str, Any]] = []
    if supabase_client.is_enabled():
        try:
            rows = supabase_client.get_llm_usage_history(hours=hours, alias=alias)
            source = "supabase"
        except Exception:
            rows = ai_usage_store.recent(alias=alias, limit=200)
            source = "memory_fallback"
    else:
        rows = ai_usage_store.recent(alias=alias, limit=200)
    summary = _summarize_ai_buckets(rows)
    return {
        "source": source,
        "supabase_enabled": supabase_client.is_enabled(),
        "hours": hours,
        "totals": summary["totals"],
        "by_alias": summary["by_alias"],
        "buckets": rows[:100],
    }


class AgentRunItem(BaseModel):
    run_id: str = Field(min_length=1, max_length=96)
    source: str = Field(default="dsh", max_length=32)
    repo: str = Field(default="unknown", max_length=128)
    task_id: Optional[str] = Field(default=None, max_length=64)
    status: str = Field(min_length=1, max_length=32)
    elapsed_s: Optional[float] = Field(default=None, ge=0.0)
    changed_files: List[str] = Field(default_factory=list, max_length=50)
    model: Optional[str] = Field(default=None, max_length=96)
    started_at: Optional[str] = Field(default=None, max_length=40)


class AgentRunsPayload(BaseModel):
    runs: List[AgentRunItem] = Field(default_factory=list, max_length=100)


@app.post("/api/agents/runs")
def ingest_agent_runs(
    payload: AgentRunsPayload,
    authorization: str = Header(None),
):
    """Ingestión de resúmenes de ejecuciones dsh / orchestrate-feature.py."""
    _require_metrics_bearer(authorization)
    rows = [r.model_dump() for r in payload.runs]
    for row in rows:
        agent_runs_store.upsert(row)
    persisted = supabase_client.sync_agent_runs(rows)
    return {"ok": True, "runs": len(rows), "persisted": persisted}


@app.get("/api/agents/runs")
def list_agent_runs(
    response: Response,
    limit: int = Query(default=20, ge=1, le=100),
    _: str = Depends(get_current_user),
):
    """Lista ejecuciones recientes de agentes (Supabase o memoria)."""
    response.headers["Cache-Control"] = "private, max-age=15"
    source = "memory"
    rows: List[Dict[str, Any]] = []
    if supabase_client.is_enabled():
        try:
            rows = supabase_client.get_agent_runs(limit=limit)
            source = "supabase"
        except Exception:
            rows = agent_runs_store.recent(limit=limit)
            source = "memory_fallback"
    else:
        rows = agent_runs_store.recent(limit=limit)
    return {
        "source": source,
        "supabase_enabled": supabase_client.is_enabled(),
        "runs": rows,
    }
