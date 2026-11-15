"""Bloc A — hygiène de l'archive et des secrets.

Ces tests transforment en contrôles reproductibles les constats de la
contre-vérification :

* l'archive livrée ne doit contenir ni ``.env``, ni certificat, ni sauvegarde,
  ni base locale, ni dossier ``backups/`` ;
* les fichiers parasites constatés ne doivent plus être livrés ;
* ``backend/.env.example`` doit couvrir tous les paramètres et ne contenir
  aucune valeur réelle ;
* la configuration gitleaks ne doit pas exempter les fichiers ``.env``.

Ils s'exécutent sans base de données : aucun marqueur n'est requis.
"""
from __future__ import annotations

import re
import sys
import tomllib
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = PROJECT_ROOT / "backend"
SCRIPTS_DIR = PROJECT_ROOT / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

PARASITE_FILES = (
    BACKEND_DIR / "aff_test.py",
    BACKEND_DIR / "fix_referential.py",
    BACKEND_DIR / "fix_statuses.py",
    BACKEND_DIR / "generate_affordability.py",
    BACKEND_DIR / "run_lot2.py",
    BACKEND_DIR / "test_newline.py",
    BACKEND_DIR / "build-api.exit",
    BACKEND_DIR / "requirements.txt;C",
    PROJECT_ROOT / "build-api.exit",
    PROJECT_ROOT / "creditrisk.db",
)

# Motifs interdits dans l'archive, indépendamment du script qui la construit.
FORBIDDEN_ENTRY = re.compile(
    r"(^|/)\.env$"                 # .env (les .env.example restent autorisés)
    r"|(^|/)backups(/|$)"           # dossier backups
    r"|\.pem$"                      # certificats et clés
    r"|\.(key|crt|p12|pfx)$"
    r"|\.dump(\.gz)?$"              # sauvegardes PostgreSQL
    r"|\.(db|sqlite|sqlite3)$"      # bases locales
    r"|(^|/)(venv|\.venv|node_modules|__pycache__|\.pytest_cache)/"
)

EXPECTED_ENTRIES = (
    "README.md",
    "backend/alembic.ini",
    "backend/app/main.py",
    "backend/tests/conftest.py",
    "frontend/package.json",
    "scripts/build_clean_archive.py",
    ".github/workflows/ci.yml",
    "backend/.env.example",
)

SECRET_KEYS = (
    "DATABASE_URL",
    "JWT_SECRET_KEY",
    "GEMINI_API_KEY",
    "RESPAN_API_KEY",
    "AI_LOCAL_API_KEY",
    "OIDC_CLIENT_SECRET",
)
PLACEHOLDER_MARKERS = (
    "remplacer",
    "change_me",
    "change-me",
    "changeme",
    "exemple",
    "example",
    "devpassword",
    "motdepasse",
)


def _read_env_example() -> dict[str, str]:
    values: dict[str, str] = {}
    for line in (BACKEND_DIR / ".env.example").read_text(encoding="utf-8").splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("#") or "=" not in stripped:
            continue
        key, _, value = stripped.partition("=")
        values[key.strip()] = value.strip()
    return values


def _build_archive(target: Path) -> Path:
    """Construit l'archive ; échoue clairement si la commande n'existe pas."""
    try:
        from build_clean_archive import build_archive
    except ImportError as exc:  # pragma: no cover - exercé avant la correction
        pytest.fail(f"scripts/build_clean_archive.py est absent : {exc}")
    return build_archive(target, root=PROJECT_ROOT)


# ---------------------------------------------------------------------------
# 1. Fichiers parasites et artefacts locaux
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("path", PARASITE_FILES, ids=lambda p: p.name)
def test_fichier_parasite_absent(path: Path):
    assert not path.exists(), f"Fichier parasite encore livré : {path.relative_to(PROJECT_ROOT)}"


def test_sauvegardes_et_certificats_absents_du_projet():
    assert not (PROJECT_ROOT / "backups").exists(), "Le dossier backups/ ne doit pas être livré"
    pem_files = sorted((PROJECT_ROOT / "deploy" / "certs").glob("*.pem"))
    assert pem_files == [], f"Certificats encore présents : {[p.name for p in pem_files]}"


def test_le_fichier_env_local_reste_hors_archive(tmp_path: Path):
    # Le .env de travail peut exister sur le poste ; il ne doit jamais être livré.
    assert (BACKEND_DIR / ".env.example").is_file()
    archive = _build_archive(tmp_path / "archive.zip")
    import zipfile

    with zipfile.ZipFile(archive) as bundle:
        assert "backend/.env" not in bundle.namelist()


# ---------------------------------------------------------------------------
# 2. Configuration d'exemple
# ---------------------------------------------------------------------------
def test_env_example_couvre_tous_les_parametres():
    from app.config import Settings

    # APP_ENV est le nom canonique ; ENVIRONMENT reste accepté comme synonyme.
    declared = {name.upper() for name in Settings.model_fields}
    example = set(_read_env_example())
    missing = sorted(declared - example)
    assert missing == [], f"Paramètres absents de backend/.env.example : {missing}"


def test_env_example_ne_contient_aucun_secret_reel():
    values = _read_env_example()
    for key in SECRET_KEYS:
        value = values.get(key, "")
        if not value:
            continue
        lowered = value.lower()
        assert any(marker in lowered for marker in PLACEHOLDER_MARKERS), (
            f"{key} contient une valeur qui ne ressemble pas à un modèle : "
            "aucune valeur réelle ne doit figurer dans .env.example"
        )


# ---------------------------------------------------------------------------
# 3. gitleaks
# ---------------------------------------------------------------------------
def test_gitleaks_n_exempte_pas_les_fichiers_env():
    config = tomllib.loads((PROJECT_ROOT / ".gitleaks.toml").read_text(encoding="utf-8"))
    patterns = config.get("allowlist", {}).get("paths", [])
    for pattern in patterns:
        assert re.search(pattern, "backend/.env") is None, (
            f"Le motif gitleaks {pattern!r} exempte backend/.env : une fuite serait invisible"
        )
        assert re.search(pattern, "deploy/prod.env") is None, (
            f"Le motif gitleaks {pattern!r} exempte deploy/prod.env"
        )


# ---------------------------------------------------------------------------
# 4. Archive propre
# ---------------------------------------------------------------------------
def test_archive_propre_ne_contient_aucune_entree_interdite(tmp_path: Path):
    archive = _build_archive(tmp_path / "archive.zip")
    import zipfile

    with zipfile.ZipFile(archive) as bundle:
        names = bundle.namelist()
    forbidden = sorted(name for name in names if FORBIDDEN_ENTRY.search(name))
    assert forbidden == [], f"Entrées interdites dans l'archive : {forbidden}"
    assert not any(name.endswith("/.env") or name == ".env" for name in names)


def test_archive_propre_contient_les_fichiers_attendus(tmp_path: Path):
    archive = _build_archive(tmp_path / "archive.zip")
    import zipfile

    with zipfile.ZipFile(archive) as bundle:
        names = set(bundle.namelist())
    missing = sorted(entry for entry in EXPECTED_ENTRIES if entry not in names)
    assert missing == [], f"Fichiers attendus absents de l'archive : {missing}"
