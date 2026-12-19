"""Read-only Codebase Memory MCP CLI bridge for ollama-agent.

Runs `/home/merolhack/.local/bin/codebase-memory-mcp cli <tool> <json>` without shell=True,
enforces strict project/pattern validation, POSIX-only semantics, and hard timeouts.
"""

import asyncio
import json
import os
import re
from pathlib import Path
from typing import Any, Dict, Optional

DEFAULT_CBM_BIN = "/home/merolhack/.local/bin/codebase-memory-mcp"
PROJECT_NAME_RE = re.compile(r"^[A-Za-z0-9._-]{1,160}$")
ALLOWED_READ_TOOLS = frozenset(
    {"list_projects", "index_status", "get_architecture", "search_graph"}
)


class CbmBridgeError(RuntimeError):
    """Raised when the Codebase Memory CLI fails or times out."""


def resolve_cbm_bin(explicit: Optional[str] = None) -> str:
    return (explicit or os.environ.get("CBM_BIN") or DEFAULT_CBM_BIN).strip()


def validate_project_name(project: str) -> str:
    name = (project or "").strip()
    if not PROJECT_NAME_RE.match(name) or ".." in name or "/" in name or "\\" in name:
        raise ValueError("Nombre de proyecto CBM inválido.")
    return name


def validate_name_pattern(pattern: str) -> str:
    pat = (pattern or "").strip()
    if not pat or len(pat) > 128 or "\x00" in pat or "\n" in pat or "\r" in pat:
        raise ValueError("Patrón de búsqueda CBM inválido.")
    return pat


async def run_cbm_tool(
    tool: str,
    arguments: Optional[Dict[str, Any]] = None,
    *,
    cbm_bin: Optional[str] = None,
    timeout_s: float = 10.0,
) -> Dict[str, Any]:
    if tool not in ALLOWED_READ_TOOLS:
        raise ValueError(f"Herramienta CBM no permitida: {tool}")

    binary = resolve_cbm_bin(cbm_bin)
    if not Path(binary).exists():
        raise CbmBridgeError("Binario codebase-memory-mcp no disponible en el nodo.")

    payload = json.dumps(arguments or {}, ensure_ascii=False)
    proc = await asyncio.create_subprocess_exec(
        binary,
        "cli",
        tool,
        payload,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    try:
        stdout_b, stderr_b = await asyncio.wait_for(proc.communicate(), timeout=timeout_s)
    except asyncio.TimeoutError as exc:
        try:
            proc.kill()
            await proc.wait()
        except ProcessLookupError:
            pass
        raise CbmBridgeError(f"codebase-memory-mcp excedió timeout ({timeout_s:.0f}s).") from exc

    if proc.returncode != 0:
        err_msg = stderr_b.decode("utf-8", errors="replace").strip()[:200]
        raise CbmBridgeError(err_msg or f"codebase-memory-mcp terminó con código {proc.returncode}.")

    raw = stdout_b.decode("utf-8", errors="replace").strip()
    if not raw:
        return {"tool": tool, "result": None}
    try:
        parsed = json.loads(raw)
        return {"tool": tool, "result": parsed}
    except ValueError:
        return {"tool": tool, "result": raw[:16000]}
