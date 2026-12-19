import json
import re
from dataclasses import dataclass
from typing import AsyncIterator, Dict, List, Optional, Sequence, Tuple

import httpx

OLLAMA_TIMEOUT = httpx.Timeout(connect=5.0, read=30.0, write=5.0, pool=5.0)
CLOUD_TIMEOUT = httpx.Timeout(connect=8.0, read=45.0, write=8.0, pool=8.0)

AUTO_ORCHESTRATE_MODEL = "auto:orchestrate"
NVIDIA_BASE_URL = "https://integrate.api.nvidia.com/v1"
GROQ_BASE_URL = "https://api.groq.com/openai/v1"

DEFAULT_NVIDIA_MODELS = (
    "nvidia/nemotron-3.5-lightning-30b-a3b",
    "moonshotai/kimi-k3.1-pro",
    "nvidia/nemotron-3.5-super-vl-120b-a12b",
)
DEFAULT_GROQ_MODELS = (
    "openai/gpt-oss-120b",
    "qwen/qwen3.8-27b",
    "openai/gpt-oss-20b",
)
DEFAULT_LITELLM_MODELS = (
    "qwen3-agent-no-think",
    "nemotron-lightning-nvidia",
    "nemotron-super-vl-nvidia",
    "kimi-k3-pro-nvidia",
    "groq-gpt-oss-120b",
    "cohere-command-a-plus",
)

COMMON_CONTEXT_RULES = (
    "Sin secretos hardcodeados; sin LaTeX; salida directa sin preámbulo ni bloque de pensamiento; "
    "1 artefacto por llamada; diff mínimo; tests antes de refactor."
)

STACK_CONTEXT_PROFILES = {
    "nodejs": "Node.js v20+; respeta ESM o CommonJS detectado; sin dependencias npm nuevas; timeout 8s; fetch nativo + AbortController.",
    "python": "Python 3.11+; type hints; respeta poetry/pip detectado; pytest/unittest para tests; sin dependencias nuevas; timeouts explícitos; sin prints de depuración.",
    "wordpress": "PHP 8+; estándares WordPress; no editar core; usar hooks/filtros; nonces y sanitización/escape obligatorios; WP-CLI para operaciones; no SQL directo sin prepare().",
    "otro": "Declara convenciones detectadas antes de generar código; si faltan, pide confirmación.",
}


def build_minimal_context_block(stack: Optional[str] = None) -> str:
    if stack and stack in STACK_CONTEXT_PROFILES:
        return f"{COMMON_CONTEXT_RULES}\nPerfil {stack}: {STACK_CONTEXT_PROFILES[stack]}"
    return COMMON_CONTEXT_RULES


def extract_quota_remaining_pct(headers: httpx.Headers) -> Optional[float]:
    lower_headers = {k.lower(): v for k, v in headers.items()}
    pairs = (
        ("x-ratelimit-remaining-tokens", "x-ratelimit-limit-tokens"),
        ("x-ratelimit-remaining-requests", "x-ratelimit-limit-requests"),
    )
    percentages: List[float] = []
    for rem_key, lim_key in pairs:
        if rem_key in lower_headers and lim_key in lower_headers:
            try:
                rem = float(lower_headers[rem_key])
                lim = float(lower_headers[lim_key])
                if lim > 0:
                    percentages.append(round((rem / lim) * 100.0, 2))
            except ValueError:
                continue
    return min(percentages) if percentages else None

SENSITIVE_PATTERNS = (
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"\b(?:nvapi-|gsk_|ghp_|github_pat_|AIza|sk-)[A-Za-z0-9_-]{16,}"),
    re.compile(r"\bOLLAMA_AGENT_TOKEN\b"),
    re.compile(r"\bJWT_SECRET_KEY\b"),
    re.compile(r"\bSERVER_INGEST_TOKEN\b"),
    re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._+/=-]{20,}"),
)


@dataclass(frozen=True)
class ProviderRoute:
    full_id: str
    provider: str
    model_id: str


def contains_sensitive_material(text: str) -> bool:
    return any(pattern.search(text) for pattern in SENSITIVE_PATTERNS)


def parse_model_route(model_name: str) -> ProviderRoute:
    if model_name.startswith("litellm:"):
        return ProviderRoute(full_id=model_name, provider="litellm", model_id=model_name[8:])
    if model_name.startswith("nvidia:"):
        return ProviderRoute(full_id=model_name, provider="nvidia", model_id=model_name[7:])
    if model_name.startswith("groq:"):
        return ProviderRoute(full_id=model_name, provider="groq", model_id=model_name[5:])
    if model_name.startswith("ollama:"):
        return ProviderRoute(full_id=model_name, provider="ollama", model_id=model_name[7:])
    return ProviderRoute(full_id=model_name, provider="ollama", model_id=model_name)


def build_orchestration_catalog(
    local_ollama_models: Sequence[str],
    nvidia_models: Sequence[str],
    groq_models: Sequence[str],
    litellm_models: Sequence[str] = (),
) -> Dict[str, object]:
    flat_models: List[str] = []
    has_cloud = bool(nvidia_models or groq_models or litellm_models)
    if has_cloud and local_ollama_models:
        flat_models.append(AUTO_ORCHESTRATE_MODEL)

    flat_models.extend(local_ollama_models)
    flat_models.extend(f"litellm:{m}" for m in litellm_models)
    flat_models.extend(f"groq:{m}" for m in groq_models)
    flat_models.extend(f"nvidia:{m}" for m in nvidia_models)

    if not has_cloud:
        return {"models": flat_models}

    providers_map: Dict[str, List[str]] = {
        "ollama": list(local_ollama_models),
        "groq": [f"groq:{m}" for m in groq_models],
        "nvidia": [f"nvidia:{m}" for m in nvidia_models],
    }
    if litellm_models:
        providers_map["litellm"] = [f"litellm:{m}" for m in litellm_models]

    return {
        "models": flat_models,
        "orchestration": {
            "auto": bool(local_ollama_models),
            "litellm_enabled": bool(litellm_models),
            "providers": providers_map,
        },
    }


def plan_execution_candidates(
    requested_model: str,
    local_ollama_models: Sequence[str],
    nvidia_models: Sequence[str],
    groq_models: Sequence[str],
    sensitive_detected: bool,
    has_project_context: bool,
    mode: str,
    task_category: Optional[str] = None,
) -> Tuple[List[ProviderRoute], Optional[str]]:
    local_preferred = (
        "qwen3:8b-agent"
        if "qwen3:8b-agent" in local_ollama_models
        else (local_ollama_models[0] if local_ollama_models else None)
    )

    if sensitive_detected or task_category == "secretos_offline":
        if not local_preferred:
            return [], "Se detectó material sensible y no hay modelos Ollama locales disponibles."
        routes = [parse_model_route(local_preferred)]
        if requested_model != local_preferred:
            reason = (
                "Gatekeeper de privacidad: contenido sensible enrutado solo a Ollama local."
                if sensitive_detected
                else "Categoría secretos_offline enrutada exclusivamente a Ollama local."
            )
            return routes, reason
        return routes, None

    if requested_model == AUTO_ORCHESTRATE_MODEL:
        candidates: List[ProviderRoute] = []
        if task_category in ("boilerplate", "auditoria"):
            if "openai/gpt-oss-120b" in groq_models:
                candidates.append(ProviderRoute("groq:openai/gpt-oss-120b", "groq", "openai/gpt-oss-120b"))
            if "qwen/qwen3.8-27b" in groq_models:
                candidates.append(ProviderRoute("groq:qwen/qwen3.8-27b", "groq", "qwen/qwen3.8-27b"))
        elif task_category == "arquitectura":
            if "moonshotai/kimi-k3.1-pro" in nvidia_models:
                candidates.append(ProviderRoute("nvidia:moonshotai/kimi-k3.1-pro", "nvidia", "moonshotai/kimi-k3.1-pro"))
            if "nvidia/nemotron-3.5-lightning-30b-a3b" in nvidia_models:
                candidates.append(
                    ProviderRoute(
                        "nvidia:nvidia/nemotron-3.5-lightning-30b-a3b",
                        "nvidia",
                        "nvidia/nemotron-3.5-lightning-30b-a3b",
                    )
                )
            if "openai/gpt-oss-120b" in groq_models:
                candidates.append(ProviderRoute("groq:openai/gpt-oss-120b", "groq", "openai/gpt-oss-120b"))
        elif task_category in ("edicion_codigo", "documentacion_wiki", "navegacion"):
            if "nvidia/nemotron-3.5-lightning-30b-a3b" in nvidia_models:
                candidates.append(
                    ProviderRoute(
                        "nvidia:nvidia/nemotron-3.5-lightning-30b-a3b",
                        "nvidia",
                        "nvidia/nemotron-3.5-lightning-30b-a3b",
                    )
                )
            if "openai/gpt-oss-120b" in groq_models:
                candidates.append(ProviderRoute("groq:openai/gpt-oss-120b", "groq", "openai/gpt-oss-120b"))
        elif has_project_context or mode == "propose_diff":
            if "nvidia/nemotron-3.5-lightning-30b-a3b" in nvidia_models:
                candidates.append(
                    ProviderRoute(
                        "nvidia:nvidia/nemotron-3.5-lightning-30b-a3b",
                        "nvidia",
                        "nvidia/nemotron-3.5-lightning-30b-a3b",
                    )
                )
            if "openai/gpt-oss-120b" in groq_models:
                candidates.append(ProviderRoute("groq:openai/gpt-oss-120b", "groq", "openai/gpt-oss-120b"))
            if "moonshotai/kimi-k3.1-pro" in nvidia_models:
                candidates.append(ProviderRoute("nvidia:moonshotai/kimi-k3.1-pro", "nvidia", "moonshotai/kimi-k3.1-pro"))
        else:
            if "openai/gpt-oss-120b" in groq_models:
                candidates.append(ProviderRoute("groq:openai/gpt-oss-120b", "groq", "openai/gpt-oss-120b"))
            if "nvidia/nemotron-3.5-lightning-30b-a3b" in nvidia_models:
                candidates.append(
                    ProviderRoute(
                        "nvidia:nvidia/nemotron-3.5-lightning-30b-a3b",
                        "nvidia",
                        "nvidia/nemotron-3.5-lightning-30b-a3b",
                    )
                )
            if "moonshotai/kimi-k3.1-pro" in nvidia_models:
                candidates.append(ProviderRoute("nvidia:moonshotai/kimi-k3.1-pro", "nvidia", "moonshotai/kimi-k3.1-pro"))

        if local_preferred:
            candidates.append(parse_model_route(local_preferred))
        return candidates, None

    primary = parse_model_route(requested_model)
    candidates = [primary]
    if primary.provider in ("groq", "nvidia", "litellm"):
        if primary.provider == "groq" and "nvidia/nemotron-3.5-lightning-30b-a3b" in nvidia_models:
            candidates.append(
                ProviderRoute(
                    "nvidia:nvidia/nemotron-3.5-lightning-30b-a3b",
                    "nvidia",
                    "nvidia/nemotron-3.5-lightning-30b-a3b",
                )
            )
        if local_preferred:
            candidates.append(parse_model_route(local_preferred))
    return candidates, None


async def stream_ollama_chat(
    ollama_base_url: str,
    model_id: str,
    messages: List[Dict[str, str]],
    max_tokens: int,
    transport: Optional[httpx.AsyncBaseTransport] = None,
) -> AsyncIterator[str]:
    chat_payload: Dict[str, object] = {
        "model": model_id,
        "messages": messages,
        "stream": True,
        "options": {"num_predict": max_tokens},
    }
    if model_id.startswith("qwen3") and "-vl" not in model_id:
        chat_payload["think"] = False

    completed = False
    async with httpx.AsyncClient(timeout=OLLAMA_TIMEOUT, transport=transport) as client:
        async with client.stream(
            "POST",
            ollama_base_url + "/api/chat",
            json=chat_payload,
        ) as response:
            response.raise_for_status()
            async for line in response.aiter_lines():
                if not line:
                    continue
                payload = json.loads(line)
                if not isinstance(payload, dict):
                    raise ValueError("Ollama devolvió una respuesta inválida.")
                if payload.get("error"):
                    raise RuntimeError("Ollama informó un error de inferencia.")

                message = payload.get("message")
                content = message.get("content") if isinstance(message, dict) else None
                if isinstance(content, str) and content:
                    yield content
                if payload.get("done") is True:
                    completed = True
                    return

    if not completed:
        raise RuntimeError("Ollama cerró la respuesta antes de completarla.")


async def stream_openai_compatible_chat(
    base_url: str,
    api_key: str,
    model_id: str,
    messages: List[Dict[str, str]],
    max_tokens: int,
    transport: Optional[httpx.AsyncBaseTransport] = None,
    meta_out: Optional[Dict[str, object]] = None,
) -> AsyncIterator[str]:
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "Accept": "text/event-stream",
    }
    payload: Dict[str, object] = {
        "model": model_id,
        "messages": messages,
        "stream": True,
        "max_tokens": max_tokens,
        "temperature": 0.2,
    }
    if model_id.startswith("nvidia/nemotron"):
        payload["chat_template_kwargs"] = {"enable_thinking": False}

    async with httpx.AsyncClient(timeout=CLOUD_TIMEOUT, transport=transport) as client:
        async with client.stream(
            "POST",
            base_url.rstrip("/") + "/chat/completions",
            headers=headers,
            json=payload,
        ) as response:
            if meta_out is not None:
                meta_out["quota_remaining_pct"] = extract_quota_remaining_pct(response.headers)
            response.raise_for_status()
            async for line in response.aiter_lines():
                if not line or not line.startswith("data:"):
                    continue
                data_part = line[5:].strip()
                if data_part == "[DONE]":
                    return
                chunk = json.loads(data_part)
                choices = chunk.get("choices") if isinstance(chunk, dict) else None
                if not isinstance(choices, list) or not choices:
                    continue
                delta = choices[0].get("delta") if isinstance(choices[0], dict) else None
                content = delta.get("content") if isinstance(delta, dict) else None
                if isinstance(content, str) and content:
                    yield content
