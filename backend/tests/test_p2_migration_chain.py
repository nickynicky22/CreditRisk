"""Le bloc D garantit qu'une base neuve est entièrement décrite par Alembic.

Le test construit un schéma PostgreSQL jetable, y applique ``upgrade head``, puis
compare le résultat aux modèles SQLAlchemy. Il est ignoré si PostgreSQL n'est pas
joignable ou si le rôle courant ne peut pas créer de schéma.
"""
from __future__ import annotations

import inspect
import os
import subprocess
import sys
import uuid
from pathlib import Path
from urllib.parse import quote

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import DBAPIError

from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext
from alembic.script import ScriptDirectory

from app.config import settings
from app.database import Base
import app.models  # noqa: F401  (enregistre toutes les tables)

BACKEND = Path(__file__).resolve().parents[1]
POSTGRES = settings.database_url.startswith("postgresql")


def _config() -> Config:
    return Config(str(BACKEND / "alembic.ini"))


@pytest.mark.skipif(not POSTGRES, reason="PostgreSQL requis pour vérifier la chaîne")
def test_alembic_a_une_seule_tete():
    heads = ScriptDirectory.from_config(_config()).get_heads()
    assert heads == ["0011_schema_convergence"], f"têtes multiples : {heads}"


@pytest.mark.skipif(not POSTGRES, reason="PostgreSQL requis pour vérifier la chaîne")
def test_upgrade_head_reproduit_le_schema_des_modeles():
    schema = f"mig_check_{uuid.uuid4().hex[:8]}"
    admin = create_engine(settings.database_url)
    try:
        try:
            with admin.begin() as conn:
                conn.execute(text(f'CREATE SCHEMA "{schema}"'))
        except DBAPIError as exc:
            pytest.skip(f"création de schéma impossible : {exc.orig}")

        url = settings.database_url + (
            "&" if "?" in settings.database_url else "?"
        ) + "options=" + quote(f"-csearch_path={schema}")
        env = dict(os.environ, DATABASE_URL=url, PYTHONIOENCODING="utf-8")
        result = subprocess.run(
            [sys.executable, "-m", "alembic", "upgrade", "head"],
            cwd=BACKEND,
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        assert result.returncode == 0, (
            f"alembic upgrade head a échoué :\n{result.stdout}\n{result.stderr}"
        )

        engine = create_engine(url)
        try:
            with engine.connect() as conn:
                assert conn.execute(text("SELECT current_schema()")).scalar() == schema
                tables = conn.execute(
                    text(
                        "SELECT count(*) FROM information_schema.tables "
                        "WHERE table_schema = :schema AND table_type = 'BASE TABLE'"
                    ),
                    {"schema": schema},
                ).scalar()
                assert tables == 76, f"{tables} tables créées au lieu de 76"

                context = MigrationContext.configure(
                    conn, opts={"compare_type": True}
                )
                differences = compare_metadata(context, Base.metadata)
                assert differences == [], (
                    "écart entre la chaîne Alembic et les modèles : "
                    f"{differences}"
                )
        finally:
            engine.dispose()
    finally:
        try:
            with admin.begin() as conn:
                conn.execute(text(f'DROP SCHEMA IF EXISTS "{schema}" CASCADE'))
        finally:
            admin.dispose()


def test_le_demarrage_n_ecrit_plus_de_schema():
    """Les migrations sont la seule autorité : aucun CREATE/ALTER au démarrage."""
    import app.main

    assert not hasattr(app.main, "ensure_security_tables")
    source = inspect.getsource(app.main._startup).upper()
    assert "CREATE TABLE" not in source
    assert "ALTER TABLE" not in source
