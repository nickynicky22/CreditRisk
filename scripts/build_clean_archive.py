#!/usr/bin/env python3
"""Construit l'archive livrable propre de CreditRisk AI.

L'archive ne contient que le code, les tests, la documentation et les modèles
de configuration. Sont exclus, quel que soit leur emplacement :

* les secrets et fichiers de configuration locale (``.env``, ``*.pem``,
  ``*.key``, ``*.crt``) ;
* les sauvegardes et bases locales (``*.dump``, ``*.db``, ``*.sqlite*``) ;
* les dossiers ``backups/``, ``logs/``, ``storage/``, les environnements
  virtuels, ``node_modules``, les caches et les sorties de build ;
* les fichiers d'état locaux (``*.exit``, ``*.log``, ``*.zip``).

Usage :
    python scripts/build_clean_archive.py
    python scripts/build_clean_archive.py --output dist/archive.zip --check
    python scripts/build_clean_archive.py --check-only dist/archive.zip
"""
from __future__ import annotations

import argparse
import os
import sys
import zipfile
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

PROJECT_ROOT = Path(__file__).resolve().parents[1]

# Dossiers jamais livrés (comparaison sur chaque composant du chemin relatif).
FORBIDDEN_DIRS = {
    ".git",
    ".freebuff",
    ".cloud-attachments",
    ".idea",
    ".vscode",
    ".mypy_cache",
    ".ruff_cache",
    ".pytest_cache",
    "__pycache__",
    "backups",
    "dist",
    "htmlcov",
    "logs",
    "node_modules",
    "storage",
    "venv",
    ".venv",
}

# Suffixes jamais livrés.
FORBIDDEN_SUFFIXES = (
    ".pem",
    ".key",
    ".crt",
    ".p12",
    ".pfx",
    ".dump",
    ".db",
    ".sqlite",
    ".sqlite3",
    ".pyc",
    ".pyo",
    ".log",
    ".zip",
    ".exit",
    ".bak",
)

# Noms exacts jamais livrés (les modèles ``*.example`` restent autorisés).
FORBIDDEN_NAMES = {".env", ".DS_Store"}


def _reason(relative: PurePosixPath) -> str | None:
    """Retourne la raison d'exclusion, ou None si le fichier est livrable."""
    lowered_parts = [part.lower() for part in relative.parts]
    for part in lowered_parts:
        if part in FORBIDDEN_DIRS:
            return f"dossier exclu « {part} »"
    name = lowered_parts[-1]
    if name in FORBIDDEN_NAMES:
        return "fichier de configuration ou d'état local"
    if name.endswith(".dump.gz"):
        return "sauvegarde PostgreSQL"
    if name.endswith(FORBIDDEN_SUFFIXES):
        return "extension exclue"
    return None


def is_forbidden(relative: PurePosixPath) -> bool:
    return _reason(relative) is not None


def _walk(root: Path):
    """Parcourt l'arbre en élaguant les dossiers exclus (jamais de node_modules)."""
    for dirpath, dirnames, filenames in os.walk(root, topdown=True):
        current = Path(dirpath)
        dirnames[:] = sorted(
            name
            for name in dirnames
            if name.lower() not in FORBIDDEN_DIRS
        )
        for filename in sorted(filenames):
            absolute = current / filename
            relative = PurePosixPath(absolute.relative_to(root).as_posix())
            if not is_forbidden(relative):
                yield absolute, relative


def build_archive(dest: Path, root: Path = PROJECT_ROOT) -> Path:
    """Écrit l'archive ``dest`` et retourne son chemin."""
    root = Path(root).resolve()
    dest = Path(dest)
    if not dest.is_absolute():
        dest = Path.cwd() / dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    entries = list(_walk(root))
    with zipfile.ZipFile(dest, "w", compression=zipfile.ZIP_DEFLATED) as bundle:
        for absolute, relative in entries:
            bundle.write(absolute, arcname=relative.as_posix())
    return dest


def check_archive(archive: Path) -> list[str]:
    """Retourne les entrées interdites présentes dans l'archive."""
    forbidden: list[str] = []
    with zipfile.ZipFile(archive) as bundle:
        for name in bundle.namelist():
            if is_forbidden(PurePosixPath(name)):
                forbidden.append(name)
    return sorted(forbidden)


def _default_output() -> Path:
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    return PROJECT_ROOT / "dist" / f"CreditRisk_AI_clean_{stamp}.zip"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=None, help="chemin de l'archive produite")
    parser.add_argument("--root", type=Path, default=PROJECT_ROOT, help="racine à archiver")
    parser.add_argument(
        "--check",
        action="store_true",
        help="vérifie l'archive produite et échoue si une entrée est interdite",
    )
    parser.add_argument(
        "--check-only",
        type=Path,
        default=None,
        help="vérifie une archive existante sans en produire",
    )
    args = parser.parse_args(argv)

    if args.check_only is not None:
        archive = args.check_only
    else:
        archive = build_archive(args.output or _default_output(), root=args.root)

    with zipfile.ZipFile(archive) as bundle:
        count = len(bundle.namelist())
    print(f"Archive : {archive}")
    print(f"Fichiers : {count}")

    if args.check or args.check_only is not None:
        forbidden = check_archive(archive)
        if forbidden:
            print("Entrées interdites :", file=sys.stderr)
            for name in forbidden:
                print(f"  - {name}", file=sys.stderr)
            return 1
        print("Contrôle : aucune entrée interdite.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
