import os
import re
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import List, Optional, Sequence, Tuple

PROJECT_NAME_RE = re.compile(r"^[A-Za-z0-9._-]+$")
FILE_RANGE_RE = re.compile(r"^(?P<path>.+?)(?:#L(?P<start>\d+)(?:-L?(?P<end>\d+))?)$")
EXCLUDED_DIRS = frozenset(
    {
        ".git",
        "node_modules",
        ".next",
        "out",
        ".venv",
        "venv",
        "vendor",
        "__pycache__",
        ".codebase-memory",
        "dist",
        "build",
    }
)
BLOCKED_FILE_NAMES = frozenset(
    {
        ".env",
        "wp-config.php",
        "id_rsa",
        "id_ed25519",
        "id_ecdsa",
    }
)
BLOCKED_SUFFIXES = (".pem", ".key", ".token", ".p12", ".pfx", ".sqlite", ".db")
ALLOWED_TEXT_EXTENSIONS = frozenset(
    {
        ".md",
        ".txt",
        ".py",
        ".ts",
        ".tsx",
        ".js",
        ".jsx",
        ".mjs",
        ".cjs",
        ".json",
        ".yaml",
        ".yml",
        ".toml",
        ".php",
        ".html",
        ".css",
        ".scss",
        ".sh",
        ".ps1",
        ".sql",
        ".xml",
        ".example",
    }
)
MAX_CONTEXT_FILES = 5
MAX_FILE_BYTES = 8192
MAX_TOTAL_CONTEXT_BYTES = 24576


@dataclass(frozen=True)
class ProjectInfo:
    name: str
    has_git: bool
    branch: Optional[str]


def resolve_default_projects_root() -> Optional[Path]:
    configured = os.environ.get("WSL_PROJECTS_ROOT", "").strip()
    if configured:
        candidate = Path(configured)
        return candidate if candidate.is_dir() else None

    for default_path in (
        r"\\wsl.localhost\ubuntu-20.04\home\merolhack\fl",
        "/home/merolhack/fl",
    ):
        candidate = Path(default_path)
        if candidate.is_dir():
            return candidate
    return None


def is_valid_project_name(name: str) -> bool:
    if not name or name in (".", ".."):
        return False
    return bool(PROJECT_NAME_RE.match(name))


def is_blocked_filename(filename: str) -> bool:
    lower = filename.lower()
    if lower in BLOCKED_FILE_NAMES:
        return True
    if lower.startswith(".env.") and lower != ".env.example":
        return True
    if "zone.identifier" in lower:
        return True
    if lower.startswith("secrets.") or lower.startswith("credentials."):
        return True
    return lower.endswith(BLOCKED_SUFFIXES)


def _read_git_branch(project_dir: Path) -> Optional[str]:
    head_file = project_dir / ".git" / "HEAD"
    if not head_file.is_file():
        return None
    try:
        raw = head_file.read_text(encoding="utf-8", errors="ignore").strip()
    except OSError:
        return None
    prefix = "ref: refs/heads/"
    if raw.startswith(prefix):
        return raw[len(prefix) :]
    return raw[:12] if raw else None


def resolve_project_dir(root: Optional[Path], project_name: str) -> Path:
    if root is None or not root.is_dir():
        raise FileNotFoundError("La raíz de proyectos WSL no está disponible.")
    if not is_valid_project_name(project_name):
        raise ValueError("Nombre de proyecto inválido.")

    root_resolved = root.resolve()
    project_dir = (root_resolved / project_name).resolve()
    if not project_dir.is_relative_to(root_resolved) or project_dir == root_resolved:
        raise ValueError("Ruta de proyecto fuera del espacio permitido.")
    if not project_dir.is_dir():
        raise FileNotFoundError("El proyecto solicitado no existe.")
    return project_dir


def list_projects(root: Optional[Path]) -> List[ProjectInfo]:
    if root is None or not root.is_dir():
        return []

    items: List[ProjectInfo] = []
    try:
        entries = sorted(root.iterdir(), key=lambda entry: entry.name.lower())
    except OSError:
        return []

    for entry in entries:
        if entry.name.startswith(".") or not is_valid_project_name(entry.name):
            continue
        try:
            if not entry.is_dir():
                continue
        except OSError:
            continue
        has_git = (entry / ".git").exists()
        branch = _read_git_branch(entry) if has_git else None
        items.append(ProjectInfo(name=entry.name, has_git=has_git, branch=branch))
    return items


def list_project_files(
    root: Optional[Path],
    project_name: str,
    limit: int = 250,
) -> List[str]:
    project_dir = resolve_project_dir(root, project_name)
    results: List[str] = []

    for dirpath, dirnames, filenames in os.walk(project_dir):
        dirnames[:] = sorted(
            d
            for d in dirnames
            if d not in EXCLUDED_DIRS and not d.startswith(".")
        )
        for filename in sorted(filenames):
            if is_blocked_filename(filename):
                continue
            ext = Path(filename).suffix.lower()
            if ext and ext not in ALLOWED_TEXT_EXTENSIONS:
                continue

            full_path = Path(dirpath) / filename
            rel = full_path.relative_to(project_dir).as_posix()
            results.append(rel)
            if len(results) >= limit:
                return results
    return results


def _parse_file_spec(raw_spec: str) -> Tuple[str, Optional[int], Optional[int]]:
    trimmed = raw_spec.strip()
    match = FILE_RANGE_RE.match(trimmed)
    if not match:
        return trimmed, None, None
    start_line = int(match.group("start"))
    end_group = match.group("end")
    end_line = int(end_group) if end_group is not None else start_line
    if start_line < 1 or end_line < start_line:
        raise ValueError("Rango de líneas inválido.")
    return match.group("path"), start_line, end_line


def read_project_context(
    root: Optional[Path],
    project_name: str,
    relative_files: Sequence[str],
) -> str:
    if len(relative_files) > MAX_CONTEXT_FILES:
        raise ValueError(
            "Se permiten máximo {} archivos de contexto por consulta.".format(
                MAX_CONTEXT_FILES
            )
        )

    project_dir = resolve_project_dir(root, project_name)
    project_resolved = project_dir.resolve()
    sections: List[str] = []
    total_bytes = 0

    for raw_rel in relative_files:
        spec_path, start_line, end_line = _parse_file_spec(raw_rel)
        clean_rel = spec_path.strip().replace("\\", "/").lstrip("/")
        posix_rel = PurePosixPath(clean_rel)
        if not clean_rel or posix_rel.is_absolute() or ".." in posix_rel.parts:
            raise ValueError("Ruta de archivo inválida.")
        if any(part in EXCLUDED_DIRS for part in posix_rel.parts):
            raise ValueError("Directorio excluido por seguridad.")
        if is_blocked_filename(posix_rel.name):
            raise PermissionError("El archivo solicitado está bloqueado por seguridad.")

        candidate = (project_resolved / Path(*posix_rel.parts)).resolve()
        if not candidate.is_relative_to(project_resolved) or not candidate.is_file():
            raise FileNotFoundError("No se encontró el archivo solicitado.")

        read_limit = MAX_FILE_BYTES * 4 if start_line is not None else MAX_FILE_BYTES
        raw_bytes = candidate.read_bytes()[:read_limit]
        if b"\x00" in raw_bytes:
            raise ValueError("Los archivos binarios no están admitidos como contexto.")

        if start_line is not None:
            all_lines = raw_bytes.decode("utf-8", errors="replace").splitlines()
            selected = all_lines[start_line - 1 : end_line]
            text = "\n".join(selected)
            encoded = text.encode("utf-8")[:MAX_FILE_BYTES]
            text = encoded.decode("utf-8", errors="replace")
            actual_end = start_line + max(0, len(selected) - 1)
            header = f"### Archivo: {clean_rel} (L{start_line}-L{actual_end})"
            chunk_len = len(encoded)
        else:
            chunk_len = len(raw_bytes)
            text = raw_bytes.decode("utf-8", errors="replace")
            header = f"### Archivo: {clean_rel}"

        if total_bytes + chunk_len > MAX_TOTAL_CONTEXT_BYTES:
            remaining = MAX_TOTAL_CONTEXT_BYTES - total_bytes
            if remaining <= 0:
                break
            text = text.encode("utf-8")[:remaining].decode("utf-8", errors="replace")
            chunk_len = remaining

        total_bytes += chunk_len
        sections.append(f"{header}\n```\n{text}\n```")

    return "\n\n".join(sections)
