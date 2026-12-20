import hmac
import json
import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import AsyncIterator, Dict, FrozenSet, List, Literal, Optional, Set, Tuple
from urllib.parse import urlsplit

import httpx
from fastapi import Depends, FastAPI, Header, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app.cbm import (
    CbmBridgeError,
    resolve_cbm_bin,
    run_cbm_tool,
    validate_name_pattern,
    validate_project_name,
)
from app.dsh_runner import (
    DshSequentialRunner,
    parse_allowed_repos,
    read_orchestrator_reports,
)
from app.services_ctl import (
    ServiceControlError,
    list_services,
    run_service_action,
)
from app.projects import (
    list_project_files,
    list_projects,
    read_project_context,
    resolve_default_projects_root,
    resolve_project_dir,
)
from app.providers import (
    AUTO_ORCHESTRATE_MODEL,
    DEFAULT_GROQ_MODELS,
    DEFAULT_LITELLM_MODELS,
    DEFAULT_NVIDIA_MODELS,
    GROQ_BASE_URL,
    NVIDIA_BASE_URL,
    OLLAMA_TIMEOUT,
    ProviderRoute,
    build_minimal_context_block,
    build_orchestration_catalog,
    contains_sensitive_material,
    plan_execution_candidates,
    stream_ollama_chat,
    stream_openai_compatible_chat,
)
from app.telemetry import elapsed_ms, estimate_tokens, record_telemetry, summarize_telemetry

MAX_PROMPT_LENGTH = 4000
MAX_OUTPUT_TOKENS = 256
MAX_CODE_OUTPUT_TOKENS = 1536


def _parse_csv_models(env_name: str, default: Tuple[str, ...]) -> Tuple[str, ...]:
    raw = os.environ.get(env_name, "").strip()
    if not raw:
        return default
    return tuple(item.strip() for item in raw.split(",") if item.strip())


@dataclass(frozen=True)
class AgentSettings:
    token: str
    allowed_models: FrozenSet[str]
    dashboard_origins: Tuple[str, ...]
    ollama_base_url: str = "http://127.0.0.1:11434"
    nvidia_api_key: str = ""
    groq_api_key: str = ""
    nvidia_allowed_models: Tuple[str, ...] = ()
    groq_allowed_models: Tuple[str, ...] = ()
    litellm_base_url: str = ""
    litellm_master_key: str = ""
    litellm_allowed_models: Tuple[str, ...] = ()
    cbm_bin: str = ""
    dsh_allowed_repos: Tuple[str, ...] = ()
    projects_root: Optional[Path] = None

    @property
    def active_nvidia_models(self) -> Tuple[str, ...]:
        if not self.nvidia_api_key:
            return ()
        return self.nvidia_allowed_models or DEFAULT_NVIDIA_MODELS

    @property
    def active_groq_models(self) -> Tuple[str, ...]:
        if not self.groq_api_key:
            return ()
        return self.groq_allowed_models or DEFAULT_GROQ_MODELS

    @property
    def active_litellm_models(self) -> Tuple[str, ...]:
        if not self.litellm_base_url:
            return ()
        return self.litellm_allowed_models or DEFAULT_LITELLM_MODELS

    @classmethod
    def from_environment(cls) -> "AgentSettings":
        token = os.environ.get("OLLAMA_AGENT_TOKEN", "")
        if len(token) < 32:
            raise RuntimeError("OLLAMA_AGENT_TOKEN must contain at least 32 characters.")

        allowed_models = frozenset(
            item.strip()
            for item in os.environ.get("OLLAMA_ALLOWED_MODELS", "").split(",")
            if item.strip()
        )
        if not allowed_models:
            raise RuntimeError("OLLAMA_ALLOWED_MODELS must list at least one model.")

        dashboard_origins = tuple(
            item.strip().rstrip("/")
            for item in os.environ.get("DASHBOARD_ORIGINS", "").split(",")
            if item.strip()
        )
        if not dashboard_origins or "*" in dashboard_origins:
            raise RuntimeError("DASHBOARD_ORIGINS must contain exact origins; wildcard is forbidden.")

        for origin in dashboard_origins:
            parsed_origin = urlsplit(origin)
            if (
                parsed_origin.scheme not in ("http", "https")
                or not parsed_origin.netloc
                or parsed_origin.path
                or parsed_origin.query
                or parsed_origin.fragment
            ):
                raise RuntimeError("DASHBOARD_ORIGINS entries must be exact origins without paths.")

        ollama_base_url = os.environ.get("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")
        try:
            parsed_ollama_url = urlsplit(ollama_base_url)
            ollama_port = parsed_ollama_url.port
        except ValueError as error:
            raise RuntimeError("OLLAMA_BASE_URL is invalid.") from error

        if (
            parsed_ollama_url.scheme != "http"
            or parsed_ollama_url.hostname not in ("127.0.0.1", "localhost", "::1")
            or ollama_port != 11434
            or parsed_ollama_url.path
            or parsed_ollama_url.query
            or parsed_ollama_url.fragment
            or parsed_ollama_url.username
            or parsed_ollama_url.password
        ):
            raise RuntimeError("OLLAMA_BASE_URL must point to local Ollama on port 11434.")

        nvidia_api_key = os.environ.get("NVIDIA_API_KEY", "").strip()
        groq_api_key = os.environ.get("GROQ_API_KEY", "").strip()
        nvidia_models = (
            _parse_csv_models("NVIDIA_ALLOWED_MODELS", DEFAULT_NVIDIA_MODELS)
            if nvidia_api_key
            else ()
        )
        groq_models = (
            _parse_csv_models("GROQ_ALLOWED_MODELS", DEFAULT_GROQ_MODELS)
            if groq_api_key
            else ()
        )

        litellm_base_url = os.environ.get("LITELLM_BASE_URL", "").strip().rstrip("/")
        if litellm_base_url:
            parsed_ll = urlsplit(litellm_base_url)
            if (
                parsed_ll.scheme != "http"
                or parsed_ll.hostname not in ("127.0.0.1", "localhost", "::1")
                or not parsed_ll.port
                or parsed_ll.username
                or parsed_ll.password
            ):
                raise RuntimeError("LITELLM_BASE_URL must point to a local loopback HTTP address.")
        litellm_master_key = os.environ.get("LITELLM_MASTER_KEY", "").strip()
        litellm_models = (
            _parse_csv_models("LITELLM_ALLOWED_MODELS", DEFAULT_LITELLM_MODELS)
            if litellm_base_url
            else ()
        )

        return cls(
            token=token,
            allowed_models=allowed_models,
            dashboard_origins=dashboard_origins,
            ollama_base_url=ollama_base_url,
            nvidia_api_key=nvidia_api_key,
            groq_api_key=groq_api_key,
            nvidia_allowed_models=nvidia_models,
            groq_allowed_models=groq_models,
            litellm_base_url=litellm_base_url,
            litellm_master_key=litellm_master_key,
            litellm_allowed_models=litellm_models,
            cbm_bin=resolve_cbm_bin(),
            dsh_allowed_repos=parse_allowed_repos(),
            projects_root=resolve_default_projects_root(),
        )


class ChatRequest(BaseModel):
    model: str = Field(min_length=1, max_length=128)
    prompt: str = Field(min_length=1, max_length=MAX_PROMPT_LENGTH)
    project: Optional[str] = Field(default=None, max_length=128)
    files: Optional[List[str]] = Field(default=None, max_length=5)
    mode: Literal["chat", "propose_diff"] = "chat"
    task_category: Optional[
        Literal[
            "arquitectura",
            "edicion_codigo",
            "boilerplate",
            "secretos_offline",
            "vision",
            "navegacion",
            "auditoria",
            "documentacion_wiki",
        ]
    ] = None
    stack: Optional[Literal["python", "nodejs", "wordpress", "otro"]] = None

    class Config:
        extra = "forbid"


def _event(event_type: str, **values: str) -> str:
    payload: Dict[str, str] = {"type": event_type}
    payload.update(values)
    return "data: {}\n\n".format(json.dumps(payload, ensure_ascii=False))


def _is_model_allowed(requested_model: str, settings: AgentSettings) -> bool:
    if requested_model in settings.allowed_models:
        return True
    if requested_model == AUTO_ORCHESTRATE_MODEL:
        return bool(
            (
                settings.active_nvidia_models
                or settings.active_groq_models
                or settings.active_litellm_models
            )
            and settings.allowed_models
        )
    if requested_model.startswith("litellm:"):
        return requested_model[8:] in settings.active_litellm_models
    if requested_model.startswith("nvidia:"):
        return requested_model[7:] in settings.active_nvidia_models
    if requested_model.startswith("groq:"):
        return requested_model[5:] in settings.active_groq_models
    return False


def _build_messages(
    prompt: str,
    project: Optional[str],
    project_context: str,
    mode: str,
    stack: Optional[str] = None,
    task_category: Optional[str] = None,
) -> List[Dict[str, str]]:
    messages: List[Dict[str, str]] = []
    if project or mode == "propose_diff" or stack or task_category:
        system_lines = [
            "Eres un asistente de ingeniería operando en modo de solo lectura.",
            "No tienes herramientas de shell ni permisos de escritura directa en disco; nunca afirmes haber modificado archivos.",
        ]
        if stack or task_category:
            system_lines.append(build_minimal_context_block(stack))
        if project:
            system_lines.append(f"Proyecto seleccionado en WSL: /home/merolhack/fl/{project}.")
        if mode == "propose_diff":
            system_lines.append(
                "Responde en español con: (1) plan breve y (2) bloque de diff unificado (```diff) listo para revisar antes de aplicar."
            )
        messages.append({"role": "system", "content": "\n".join(system_lines)})

    user_content = prompt
    if project_context:
        user_content = (
            f"Contexto de archivos del proyecto `{project}`:\n\n"
            f"{project_context}\n\n"
            f"Solicitud del usuario:\n{prompt}"
        )
    messages.append({"role": "user", "content": user_content})
    return messages


async def _fetch_available_ollama_models(
    ollama_base_url: str,
    transport: Optional[httpx.AsyncBaseTransport],
) -> Set[str]:
    try:
        async with httpx.AsyncClient(timeout=OLLAMA_TIMEOUT, transport=transport) as client:
            response = await client.get(ollama_base_url + "/api/tags")
            response.raise_for_status()
    except httpx.TimeoutException as error:
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail="Ollama no respondió dentro del límite de espera.",
        ) from error
    except httpx.HTTPStatusError as error:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Ollama rechazó la consulta de modelos.",
        ) from error
    except httpx.RequestError as error:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="No se pudo conectar con Ollama local.",
        ) from error

    try:
        payload = response.json()
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Ollama devolvió una respuesta inválida.",
        ) from error

    raw_models = payload.get("models") if isinstance(payload, dict) else None
    if not isinstance(raw_models, list):
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Ollama devolvió una lista de modelos inválida.",
        )

    return {
        entry["name"]
        for entry in raw_models
        if isinstance(entry, dict) and isinstance(entry.get("name"), str)
    }


def _load_requested_project_context(
    projects_root: Optional[Path],
    request: ChatRequest,
) -> str:
    if request.project:
        try:
            resolve_project_dir(projects_root, request.project)
            if request.files:
                return read_project_context(projects_root, request.project, request.files)
            return ""
        except PermissionError as error:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(error)) from error
        except ValueError as error:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error)) from error
        except FileNotFoundError as error:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error)) from error
    if request.files:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Selecciona un proyecto antes de adjuntar archivos.",
        )
    return ""


def _select_provider_stream(
    route: ProviderRoute,
    agent_settings: AgentSettings,
    messages: List[Dict[str, str]],
    max_tokens: int,
    transport: Optional[httpx.AsyncBaseTransport],
    meta_out: Dict[str, object],
) -> AsyncIterator[str]:
    if route.provider == "ollama":
        return stream_ollama_chat(
            ollama_base_url=agent_settings.ollama_base_url,
            model_id=route.model_id,
            messages=messages,
            max_tokens=max_tokens,
            transport=transport,
        )
    if route.provider == "litellm":
        return stream_openai_compatible_chat(
            base_url=agent_settings.litellm_base_url,
            api_key=agent_settings.litellm_master_key,
            model_id=route.model_id,
            messages=messages,
            max_tokens=max_tokens,
            transport=transport,
            meta_out=meta_out,
        )
    base_url = NVIDIA_BASE_URL if route.provider == "nvidia" else GROQ_BASE_URL
    api_key = agent_settings.nvidia_api_key if route.provider == "nvidia" else agent_settings.groq_api_key
    return stream_openai_compatible_chat(
        base_url=base_url,
        api_key=api_key,
        model_id=route.model_id,
        messages=messages,
        max_tokens=max_tokens,
        transport=transport,
        meta_out=meta_out,
    )


async def _stream_chat_candidates(
    candidates: List[ProviderRoute],
    request: ChatRequest,
    agent_settings: AgentSettings,
    messages: List[Dict[str, str]],
    est_in: int,
    category: str,
    gate_reason: Optional[str],
    transport: Optional[httpx.AsyncBaseTransport],
) -> AsyncIterator[str]:
    started = time.monotonic()
    last_error = "No se pudo completar la inferencia."
    last_provider = candidates[0].provider
    last_model = candidates[0].full_id
    attempts = 0
    retries = 0
    rate_limit_fallbacks = 0
    out_chars = 0
    meta_out: Dict[str, object] = {}

    has_line_range = any("#L" in f for f in (request.files or []))
    for index, route in enumerate(candidates):
        attempts += 1
        retries = index
        last_provider = route.provider
        last_model = route.full_id
        emitted_tokens = False
        max_tokens = (
            MAX_CODE_OUTPUT_TOKENS
            if (request.mode == "propose_diff" or request.project or route.provider != "ollama")
            else MAX_OUTPUT_TOKENS
        )
        token_stream = _select_provider_stream(
            route, agent_settings, messages, max_tokens, transport, meta_out
        )

        try:
            meta_announced = False
            async for token_chunk in token_stream:
                if not meta_announced:
                    meta_values = {"provider": route.provider, "model": route.full_id}
                    if gate_reason and index == 0:
                        meta_values["reason"] = gate_reason
                    elif index > 0:
                        meta_values["fallback_from"] = candidates[index - 1].full_id
                        meta_values["reason"] = last_error
                    yield _event("meta", **meta_values)
                    meta_announced = True

                emitted_tokens = True
                out_chars += len(token_chunk)
                yield _event("token", content=token_chunk)

            if not meta_announced:
                yield _event("meta", provider=route.provider, model=route.full_id)
            quota_pct = meta_out.get("quota_remaining_pct")
            record_telemetry(
                category=category,
                provider=route.provider,
                model=route.full_id,
                est_in_tokens=est_in,
                est_out_tokens=max(1, (out_chars + 3) // 4) if out_chars else 0,
                duration_ms=elapsed_ms(started),
                status="ok",
                calls=attempts,
                retries=retries,
                quota_remaining_pct=quota_pct if isinstance(quota_pct, float) else None,
                stack=request.stack,
                has_line_range=has_line_range,
            )
            yield _event("done")
            return

        except httpx.TimeoutException:
            last_error = f"{route.provider} excedió el límite de espera."
        except httpx.HTTPStatusError as error:
            code = error.response.status_code
            last_error = f"{route.provider} rechazó la solicitud (HTTP {code})."
            if code in (429, 529):
                rate_limit_fallbacks += 1
                if rate_limit_fallbacks > 1:
                    break
        except httpx.RequestError:
            last_error = f"No se pudo conectar con {route.provider}."
        except (ValueError, json.JSONDecodeError):
            last_error = f"{route.provider} devolvió una respuesta inválida."
        except RuntimeError as error:
            last_error = str(error)

        if emitted_tokens:
            record_telemetry(
                category=category,
                provider=route.provider,
                model=route.full_id,
                est_in_tokens=est_in,
                est_out_tokens=max(1, (out_chars + 3) // 4) if out_chars else 0,
                duration_ms=elapsed_ms(started),
                status="fail",
                calls=attempts,
                retries=retries,
                stack=request.stack,
                has_line_range=has_line_range,
            )
            yield _event("error", detail=last_error)
            return

    record_telemetry(
        category=category,
        provider=last_provider,
        model=last_model,
        est_in_tokens=est_in,
        est_out_tokens=0,
        duration_ms=elapsed_ms(started),
        status="fail",
        calls=attempts,
        retries=retries,
        stack=request.stack,
        has_line_range=has_line_range,
    )
    if len(candidates) == 1 and candidates[0].provider == "ollama":
        if "límite de espera" in last_error:
            yield _event(
                "error",
                detail="Ollama no envió datos durante 30 segundos; la respuesta se interrumpió.",
            )
            return
        if "No se pudo conectar" in last_error:
            yield _event("error", detail="No se pudo conectar con Ollama local.")
            return

    yield _event("error", detail=last_error)


def create_app(
    settings: Optional[AgentSettings] = None,
    transport: Optional[httpx.AsyncBaseTransport] = None,
) -> FastAPI:
    agent_settings = settings or AgentSettings.from_environment()
    app = FastAPI(
        title="Xeon-Nexus Ollama Agent",
        docs_url=None,
        redoc_url=None,
        openapi_url=None,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(agent_settings.dashboard_origins),
        allow_credentials=False,
        allow_methods=["GET", "POST", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
    )

    def require_agent_token(
        authorization: Optional[str] = Header(default=None, alias="Authorization"),
    ) -> bool:
        if not authorization or not authorization.lower().startswith("bearer "):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Se requiere el token del agente.",
                headers={"WWW-Authenticate": "Bearer"},
            )
        supplied_token = authorization[7:].strip()
        if not supplied_token or not hmac.compare_digest(supplied_token, agent_settings.token):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token del agente inválido.",
                headers={"WWW-Authenticate": "Bearer"},
            )
        return True

    @app.get("/api/models")
    async def list_models(_: bool = Depends(require_agent_token)) -> dict:
        available_models = await _fetch_available_ollama_models(
            agent_settings.ollama_base_url, transport
        )
        local_allowed = sorted(agent_settings.allowed_models.intersection(available_models))
        return build_orchestration_catalog(
            local_ollama_models=local_allowed,
            nvidia_models=agent_settings.active_nvidia_models,
            groq_models=agent_settings.active_groq_models,
            litellm_models=agent_settings.active_litellm_models,
        )

    @app.get("/api/projects")
    async def get_projects(_: bool = Depends(require_agent_token)) -> dict:
        projects = list_projects(agent_settings.projects_root)
        return {
            "root_configured": bool(agent_settings.projects_root),
            "projects": [
                {"name": item.name, "has_git": item.has_git, "branch": item.branch}
                for item in projects
            ],
        }

    @app.get("/api/projects/{project_name}/files")
    async def get_project_files(
        project_name: str,
        _: bool = Depends(require_agent_token),
    ) -> dict:
        try:
            files = list_project_files(agent_settings.projects_root, project_name)
        except ValueError as error:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error)) from error
        except FileNotFoundError as error:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error)) from error
        return {"project": project_name, "files": files}

    @app.get("/api/telemetry/summary")
    async def get_telemetry_summary(_: bool = Depends(require_agent_token)) -> dict:
        return summarize_telemetry(days=7)

    class CbmSearchRequest(BaseModel):
        project: str = Field(min_length=1, max_length=160)
        name_pattern: str = Field(min_length=1, max_length=128)
        limit: int = Field(default=25, ge=1, le=100)

        class Config:
            extra = "forbid"

    @app.get("/api/cbm/projects")
    async def cbm_list_projects(_: bool = Depends(require_agent_token)) -> dict:
        try:
            return await run_cbm_tool("list_projects", {}, cbm_bin=agent_settings.cbm_bin)
        except CbmBridgeError as error:
            raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(error)) from error

    @app.get("/api/cbm/status")
    async def cbm_index_status(project: str, _: bool = Depends(require_agent_token)) -> dict:
        try:
            safe_project = validate_project_name(project)
            return await run_cbm_tool(
                "index_status", {"project": safe_project}, cbm_bin=agent_settings.cbm_bin
            )
        except ValueError as error:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error)) from error
        except CbmBridgeError as error:
            raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(error)) from error

    @app.get("/api/cbm/architecture")
    async def cbm_architecture(project: str, _: bool = Depends(require_agent_token)) -> dict:
        try:
            safe_project = validate_project_name(project)
            return await run_cbm_tool(
                "get_architecture", {"project": safe_project}, cbm_bin=agent_settings.cbm_bin
            )
        except ValueError as error:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error)) from error
        except CbmBridgeError as error:
            raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(error)) from error

    @app.post("/api/cbm/search")
    async def cbm_search(
        request: CbmSearchRequest,
        _: bool = Depends(require_agent_token),
    ) -> dict:
        try:
            safe_project = validate_project_name(request.project)
            safe_pattern = validate_name_pattern(request.name_pattern)
            return await run_cbm_tool(
                "search_graph",
                {
                    "project": safe_project,
                    "name_pattern": safe_pattern,
                    "limit": request.limit,
                },
                cbm_bin=agent_settings.cbm_bin,
            )
        except ValueError as error:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error)) from error
        except CbmBridgeError as error:
            raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(error)) from error

    dsh_runner = DshSequentialRunner(
        allowed_repos=agent_settings.dsh_allowed_repos,
        projects_root=agent_settings.projects_root,
    )

    class DshJobRequest(BaseModel):
        repo: str = Field(min_length=1, max_length=128)
        brief: str = Field(min_length=1, max_length=2000)
        max_tasks: int = Field(default=3, ge=1, le=5)

        class Config:
            extra = "forbid"

    @app.get("/api/agents/runs")
    async def get_local_agent_runs(limit: int = 20, _: bool = Depends(require_agent_token)) -> dict:
        bounded = max(1, min(int(limit), 100))
        return {"runs": read_orchestrator_reports(limit=bounded)}

    @app.get("/api/agents/jobs")
    async def list_dsh_jobs(_: bool = Depends(require_agent_token)) -> dict:
        return dsh_runner.list_jobs()

    @app.post("/api/agents/jobs", status_code=status.HTTP_202_ACCEPTED)
    async def launch_dsh_job(
        request: DshJobRequest,
        _: bool = Depends(require_agent_token),
    ) -> dict:
        try:
            job = await dsh_runner.start_job(
                repo=request.repo,
                brief=request.brief,
                max_tasks=request.max_tasks,
            )
            return {"job": job}
        except PermissionError as error:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(error)) from error
        except BlockingIOError as error:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error)) from error
        except FileNotFoundError as error:
            raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(error)) from error
        except (ValueError, RuntimeError) as error:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error)) from error

    @app.delete("/api/agents/jobs/{job_id}")
    async def cancel_dsh_job(
        job_id: str,
        _: bool = Depends(require_agent_token),
    ) -> dict:
        try:
            job = await dsh_runner.cancel_job(job_id)
            return {"job": job}
        except KeyError as error:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error)) from error
        except ValueError as error:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error)) from error

    @app.get("/api/services")
    async def get_local_services(_: bool = Depends(require_agent_token)) -> dict:
        return {"services": await list_services()}

    @app.post("/api/services/{service_name}/{action}")
    async def control_local_service(
        service_name: str,
        action: str,
        _: bool = Depends(require_agent_token),
    ) -> dict:
        try:
            return await run_service_action(service_name, action)
        except PermissionError as error:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(error)) from error
        except ValueError as error:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(error)) from error
        except ServiceControlError as error:
            raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(error)) from error

    @app.post("/api/chat")
    async def chat(
        request: ChatRequest,
        _: bool = Depends(require_agent_token),
    ) -> StreamingResponse:
        if not _is_model_allowed(request.model, agent_settings):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="El modelo no está autorizado en este nodo.",
            )
        if not request.prompt.strip():
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="La instrucción no puede estar vacía.",
            )

        project_context = _load_requested_project_context(agent_settings.projects_root, request)
        messages = _build_messages(
            prompt=request.prompt,
            project=request.project,
            project_context=project_context,
            mode=request.mode,
            stack=request.stack,
            task_category=request.task_category,
        )
        sensitive_detected = contains_sensitive_material(request.prompt + "\n" + project_context)
        candidates, gate_reason = plan_execution_candidates(
            requested_model=request.model,
            local_ollama_models=sorted(agent_settings.allowed_models),
            nvidia_models=agent_settings.active_nvidia_models,
            groq_models=agent_settings.active_groq_models,
            sensitive_detected=sensitive_detected,
            has_project_context=bool(request.project),
            mode=request.mode,
            task_category=request.task_category,
        )
        if not candidates:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=gate_reason or "No hay proveedores autorizados disponibles.",
            )

        category = (
            "secretos_offline"
            if sensitive_detected
            else (
                request.task_category
                or ("arquitectura" if (request.mode == "propose_diff" or request.project) else "edicion_codigo")
            )
        )
        est_in = estimate_tokens(request.prompt + "\n" + project_context)
        return StreamingResponse(
            _stream_chat_candidates(
                candidates,
                request,
                agent_settings,
                messages,
                est_in,
                category,
                gate_reason,
                transport,
            ),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    return app
