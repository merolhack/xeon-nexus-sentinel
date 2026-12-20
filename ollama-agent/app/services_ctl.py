"""Allowlisted local service control for ollama-agent (WSL2).

Never exposes arbitrary shell execution and strictly forbids stopping
ollama-agent, Tailscale, sshd, or cloud services.
"""

import asyncio
import os
from pathlib import Path
import signal
import socket
from typing import Any, Dict, List, Optional, Tuple

DOCKER_CONTAINERS = ("packetstream", "earnapp", "telemetry-watcher")
ALLOWED_ACTIONS: Dict[str, Tuple[str, ...]] = {
    "packetstream": ("start", "stop", "restart"),
    "earnapp": ("start", "stop", "restart"),
    "telemetry-watcher": ("start", "stop", "restart"),
    "ai-sync": ("start", "restart"),
    "dsh-web": ("start", "stop", "restart"),
}

STATE_DIR = Path.home() / ".local" / "state" / "xeon-nexus"
DSH_PID_FILE = STATE_DIR / "dsh-web.pid"
DSH_START_SCRIPT = Path.home() / ".dsh" / "scripts" / "start-dsh-clean.sh"
DEFAULT_SYNC_SCRIPT = Path("/home/merolhack/fl/xeon-nexus-sentinel/scripts/run_ai_sync.sh")


class ServiceControlError(RuntimeError):
    """Raised when an allowlisted service action fails."""


async def _run_cmd(argv: List[str], timeout: float = 10.0) -> Tuple[int, str, str]:
    try:
        proc = await asyncio.create_subprocess_exec(
            *argv,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
    except FileNotFoundError as error:
        raise ServiceControlError(f"Binario no disponible: {argv[0]}") from error

    try:
        out_b, err_b = await asyncio.wait_for(proc.communicate(), timeout=timeout)
    except asyncio.TimeoutError as error:
        try:
            proc.kill()
            await proc.wait()
        except Exception:
            pass
        raise ServiceControlError(f"Timeout ({timeout}s) ejecutando {argv[0]}.") from error

    return (
        proc.returncode if proc.returncode is not None else -1,
        out_b.decode("utf-8", errors="replace").strip(),
        err_b.decode("utf-8", errors="replace").strip(),
    )


def _tcp_open(host: str, port: int, timeout: float = 0.4) -> bool:
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def _read_pid(pid_file: Path) -> Optional[int]:
    try:
        raw = pid_file.read_text(encoding="utf-8").strip()
        pid = int(raw)
        return pid if pid > 1 else None
    except (OSError, ValueError):
        return None


def _pid_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


async def list_services() -> List[Dict[str, Any]]:
    docker_states: Dict[str, str] = {}
    try:
        rc, out, _ = await _run_cmd(
            ["docker", "ps", "-a", "--format", "{{.Names}}\t{{.State}}"],
            timeout=5.0,
        )
        if rc == 0 and out:
            for line in out.splitlines():
                parts = line.split("\t", 1)
                if len(parts) == 2 and parts[0] in DOCKER_CONTAINERS:
                    docker_states[parts[0]] = parts[1].strip()
    except ServiceControlError:
        pass

    services: List[Dict[str, Any]] = []
    for name in DOCKER_CONTAINERS:
        state = docker_states.get(name, "unavailable")
        services.append(
            {
                "name": name,
                "kind": "docker",
                "state": state,
                "actions": list(ALLOWED_ACTIONS[name]),
            }
        )

    dsh_up = _tcp_open("127.0.0.1", 3080)
    dsh_pid = _read_pid(DSH_PID_FILE)
    services.append(
        {
            "name": "dsh-web",
            "kind": "process",
            "state": "running" if dsh_up else "stopped",
            "managed_pid": dsh_pid if (dsh_pid and _pid_alive(dsh_pid)) else None,
            "actions": list(ALLOWED_ACTIONS["dsh-web"]),
        }
    )

    sync_exists = DEFAULT_SYNC_SCRIPT.exists()
    services.append(
        {
            "name": "ai-sync",
            "kind": "script",
            "state": "ready" if sync_exists else "unavailable",
            "actions": list(ALLOWED_ACTIONS["ai-sync"]),
        }
    )
    return services


async def run_service_action(name: str, action: str) -> Dict[str, Any]:
    clean_name = (name or "").strip()
    clean_action = (action or "").strip().lower()
    allowed = ALLOWED_ACTIONS.get(clean_name)
    if allowed is None:
        raise PermissionError(f"Servicio no permitido: {clean_name}")
    if clean_action not in allowed:
        raise ValueError(f"Acción '{clean_action}' no permitida para {clean_name}.")

    if clean_name in DOCKER_CONTAINERS:
        rc, _, err = await _run_cmd(["docker", clean_action, clean_name], timeout=10.0)
        if rc != 0:
            raise ServiceControlError(err[:240] or f"docker {clean_action} falló (rc={rc}).")
        return {"name": clean_name, "action": clean_action, "status": "ok"}

    if clean_name == "ai-sync":
        if not DEFAULT_SYNC_SCRIPT.exists():
            raise ServiceControlError("Script run_ai_sync.sh no encontrado.")
        rc, _, err = await _run_cmd([str(DEFAULT_SYNC_SCRIPT)], timeout=25.0)
        if rc != 0:
            raise ServiceControlError(err[:240] or f"run_ai_sync.sh falló (rc={rc}).")
        return {"name": clean_name, "action": clean_action, "status": "ok"}

    if clean_name == "dsh-web":
        if clean_action in ("stop", "restart"):
            pid = _read_pid(DSH_PID_FILE)
            if pid and _pid_alive(pid):
                try:
                    os.kill(pid, signal.SIGTERM)
                except OSError:
                    pass
                try:
                    DSH_PID_FILE.unlink()
                except OSError:
                    pass
            elif clean_action == "stop":
                return {
                    "name": clean_name,
                    "action": clean_action,
                    "status": "noop",
                    "detail": "Sin PID administrado activo en dsh-web.pid.",
                }
        if clean_action in ("start", "restart"):
            if not DSH_START_SCRIPT.exists():
                raise ServiceControlError("Script start-dsh-clean.sh no encontrado.")
            STATE_DIR.mkdir(parents=True, exist_ok=True)
            env = dict(os.environ)
            env.setdefault("DSH_PROFILE", "web-0.3-test")
            proc = await asyncio.create_subprocess_exec(
                str(DSH_START_SCRIPT),
                "--no-open",
                env=env,
                stdout=asyncio.subprocess.DEVNULL,
                stderr=asyncio.subprocess.DEVNULL,
                start_new_session=True,
            )
            DSH_PID_FILE.write_text(str(proc.pid), encoding="utf-8")
            return {"name": clean_name, "action": clean_action, "status": "ok", "pid": proc.pid}
        return {"name": clean_name, "action": clean_action, "status": "ok"}

    raise PermissionError(f"Servicio no permitido: {clean_name}")
