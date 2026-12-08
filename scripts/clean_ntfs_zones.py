#!/usr/bin/env python3
"""Cross-platform NTFS Zone.Identifier cleaner (Python 3.8+ stdlib, anti-quoting)."""

from __future__ import annotations

import argparse
import os
from pathlib import Path
from typing import List, Tuple


EXCLUDED_DIRS = frozenset({".git", "node_modules", "vendor", ".metrics"})


def default_root() -> Path:
    return Path(__file__).resolve().parent.parent


def is_zone_identifier(filename: str) -> bool:
    return filename.endswith(":Zone.Identifier") or "Zone.Identifier" in filename


def find_zone_files(root: Path) -> List[Path]:
    matches: List[Path] = []
    for current_root, dirs, files in os.walk(str(root)):
        dirs[:] = sorted(d for d in dirs if d not in EXCLUDED_DIRS)
        for name in sorted(files):
            if is_zone_identifier(name):
                matches.append(Path(current_root) / name)
    return matches


def clean_zone_files(matches: List[Path], dry_run: bool) -> Tuple[int, int]:
    removed = 0
    errors = 0
    for path in matches:
        if dry_run:
            print(f"[DRY-RUN] {path}")
            continue
        try:
            path.unlink()
            removed += 1
            print(f"[REMOVED] {path}")
        except OSError as exc:
            errors += 1
            print(f"[ERROR] {path}: {exc}")
    return removed, errors


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Elimina archivos *:Zone.Identifier excluyendo .git, node_modules, vendor y .metrics."
    )
    parser.add_argument("--dry-run", action="store_true", help="Lista archivos sin eliminarlos")
    parser.add_argument("--root", type=Path, default=default_root(), help="Directorio raíz del repositorio")
    args = parser.parse_args()

    root = args.root.resolve()
    if not root.is_dir():
        print(f"Error: directorio raíz inválido: {root}")
        return 1

    matches = find_zone_files(root)
    removed, errors = clean_zone_files(matches, dry_run=args.dry_run)

    mode = "DRY-RUN" if args.dry_run else "CLEAN"
    print(f"[{mode}] Detectados: {len(matches)} | Eliminados: {removed} | Errores: {errors}")
    return 1 if errors > 0 else 0


if __name__ == "__main__":
    raise SystemExit(main())
