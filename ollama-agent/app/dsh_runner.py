"""Sequential (max 1 worker) dsh / orchestrate-feature.py runner and report reader.

Enforces an explicit repo allowlist (DSH_ALLOWED_REPOS), forbids git push, avoids shell=True,
and exposes non-sensitive metadata from ~/.dsh/orchestrator-reports/*.jsonl.
"""

import asyncio
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import time
from typing import Any, Dict, List, Optional, Tuple
import uuid

DEFAULT_REPORT_DIR = Path.home() / ".dsh" / "orchestrator-reports"
DEFAULT_ORCHESTRATOR_SCRIPT = Path.home() / ".dsh" / "scripts" / "orchestrate-feature.py"


def parse_allowed_repos(env_val: Optional[str] = None) -> Tuple[str, ...]:
    raw = (os.environ.get("DSH_ALLOWED_REPOS", "") if env_val is None else env_val).strip()
    if not raw:
        return ()
    return tuple(item.strip() for item in raw.split(",") if item.strip())


def read_orchestrator_reports(
    report_dir: Optional[Path] = None,
    limit: int = 20,
) -> List[Dict[str, Any]]:
    base = Path(report_dir) if report_dir else DEFAULT_REPORT_DIR
    if not base.exists():
        return []
    rows: List[Dict[str, Any]] = []
    for fp in sorted(base.glob("*.jsonl"), reverse=True):
        try:
            lines = fp.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        for idx, line in enumerate(lines):
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            task_id = str(rec.get("task") or f"t{idx + 1}")[:64]
            run_id = f"{fp.stem}-{task_id}"[:96]
            changed = rec.get("changed")
            changed_files = [str(f)[:160] for f in changed[:50]] if isinstance(changed, list) else []
            rows.append(
                {
                    "run_id": run_id,
                    "source": "dsh-orchestrator",
                    "repo": str(rec.get("repo") or "unknown")[:128],
                    "task_id": task_id,
                    "status": str(rec.get("status") or "unknown")[:32],
                    "elapsed_s": float(rec["elapsed_s"]) if rec.get("elapsed_s") is not None else None,
                    "changed_files": changed_files,
                    "model": str(rec["model"])[:96] if rec.get("model") else None,
                    "started_at": str(rec.get("ts") or "")[:40] or None,
                }
            )
            if len(rows) >= limit:
                return rows
    return rows


class DshSequentialRunner:
    """Allows at most 1 concurrent orchestrate-feature.py execution to avoid NIM 429 storms."""

    def __init__(
        self,
        allowed_repos: Tuple[str, ...] = (),
        projects_root: Optional[Path] = None,
        script_path: Optional[Path] = None,
    ) -> None:
        self.allowed_repos = frozenset(allowed_repos)
        self.projects_root = projects_root
        self.script_path = script_path or DEFAULT_ORCHESTRATOR_SCRIPT
        self._lock = asyncio.Lock()
        self._jobs: Dict[str, Dict[str, Any]] = {}
        self._active_job_id: Optional[str] = None

    def list_jobs(self) -> Dict[str, Any]:
        jobs = sorted(
            self._jobs.values(),
            key=lambda j: j.get("created_at", ""),
            reverse=True,
        )[:20]
        return {
            "active_job_id": self._active_job_id,
            "allowed_repos": sorted(self.allowed_repos),
            "jobs": jobs,
        }

    async def start_job(self, repo: str, brief: str, max_tasks: int = 3) -> Dict[str, Any]:
        clean_repo = (repo or "").strip()
        if not self.allowed_repos or clean_repo not in self.allowed_repos:
            raise PermissionError("Repositorio no incluido en DSH_ALLOWED_REPOS.")
        if not self.projects_root:
            raise RuntimeError("projects_root no configurado.")
        repo_path = (self.projects_root / clean_repo).resolve()
        root_resolved = self.projects_root.resolve()
        if root_resolved not in repo_path.parents or not repo_path.exists():
            raise ValueError("Ruta de repositorio inválida o fuera de projects_root.")
        if not self.script_path.exists():
            raise FileNotFoundError("Script orchestrate-feature.py no encontrado.")
        if self._lock.locked() or self._active_job_id is not None:
            raise BlockingIOError("Ya existe un job de dsh en ejecución (límite: 1 worker).")

        job_id = uuid.uuid4().hex[:12]
        job = {
            "job_id": job_id,
            "repo": clean_repo,
            "status": "running",
            "max_tasks": max(1, min(int(max_tasks), 5)),
            "created_at": datetime.now(timezone.utc).isoformat(),
            "finished_at": None,
            "elapsed_s": None,
            "returncode": None,
        }
        self._jobs[job_id] = job
        self._active_job_id = job_id

        asyncio.create_task(self._run_bg(job_id, repo_path, brief.strip(), job["max_tasks"]))
        return dict(job)

    async def _run_bg(self, job_id: str, repo_path: Path, brief: str, max_tasks: int) -> None:
        started = time.monotonic()
        async with self._lock:
            job = self._jobs[job_id]
            try:
                proc = await asyncio.create_subprocess_exec(
                    "python3",
                    str(self.script_path),
                    "--repo",
                    str(repo_path),
                    "--brief",
                    brief[:2000],
                    "--max-tasks",
                    str(max_tasks),
                    stdout=asyncio.subprocess.DEVNULL,
                    stderr=asyncio.subprocess.DEVNULL,
                )
                rc = await asyncio.wait_for(proc.wait(), timeout=900.0)
                job["returncode"] = rc
                job["status"] = "ok" if rc == 0 else "failed"
            except asyncio.TimeoutError:
                try:
                    proc.kill()
                    await proc.wait()
                except Exception:
                    pass
                job["status"] = "timeout"
                job["returncode"] = -1
            except Exception:
                job["status"] = "error"
                job["returncode"] = -1
            finally:
                job["elapsed_s"] = round(time.monotonic() - started, 2)
                job["finished_at"] = datetime.now(timezone.utc).isoformat()
                self._active_job_id = None
