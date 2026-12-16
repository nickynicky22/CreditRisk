"""Maintenance des sessions de démonstration.

Usage (depuis backend/) :
    venv/Scripts/python.exe scripts/demo_maintenance.py status
    venv/Scripts/python.exe scripts/demo_maintenance.py purge
    venv/Scripts/python.exe scripts/demo_maintenance.py purge-all

* ``status``    : liste les sessions actives et le nombre de schémas de démo.
* ``purge``     : révoque les sessions expirées et supprime leurs schémas.
* ``purge-all`` : révoque toutes les sessions actives (réinitialisation globale
                  des données de démonstration).

Aucune table réelle (schéma ``public``) n'est lue ni modifiée : seul le schéma
de registre ``creditrisk_demo`` et les schémas ``creditrisk_demo_<hex>`` sont
concernés.
"""
from __future__ import annotations

import pathlib
import sys
from datetime import datetime, timezone

BACKEND_DIR = pathlib.Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy import text  # noqa: E402

from app.config import settings  # noqa: E402
from app.database import engine  # noqa: E402
from app.demo import service as demo_service  # noqa: E402


def _registry() -> str:
    return demo_service._registry_schema()


def status() -> None:
    demo_service.ensure_registry()
    schema = _registry()
    now = datetime.now(timezone.utc)
    with engine.connect() as conn:
        rows = conn.execute(
            text(
                f'SELECT id, mode, schema_name, expires_at, absolute_expires_at '
                f'FROM "{schema}".demo_sessions '
                "WHERE revoked_at IS NULL ORDER BY created_at DESC"
            )
        ).mappings().all()
    active = [row for row in rows if demo_service._as_utc(row["expires_at"]) > now]
    print(f"Sessions actives : {len(active)}")
    for row in active:
        print(
            f"  {row['id']} mode={row['mode']} schema={row['schema_name']} "
            f"expire={demo_service._as_utc(row['expires_at']).isoformat()}"
        )


def purge() -> None:
    count = demo_service.purge_expired_demo_sessions()
    print(f"Sessions expirées supprimées : {count}")


def purge_all() -> None:
    demo_service.ensure_registry()
    schema = _registry()
    now = datetime.now(timezone.utc)
    with engine.begin() as conn:
        schemas = conn.execute(
            text(
                f'UPDATE "{schema}".demo_sessions '
                "SET revoked_at = :now, revoke_reason = 'reinitialisation_globale' "
                "WHERE revoked_at IS NULL RETURNING schema_name"
            ),
            {"now": now},
        ).scalars().all()
    for schema_name in schemas:
        demo_service._drop_schema(schema_name)
    print(f"Sessions réinitialisées : {len(schemas)}")


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else "status"
    if not settings.demo_mode_enabled and command != "status":
        print("Le mode démonstration est désactivé (DEMO_MODE_ENABLED=false).")
        sys.exit(1)
    if command == "status":
        status()
    elif command == "purge":
        purge()
    elif command == "purge-all":
        purge_all()
    else:
        print(__doc__)
        sys.exit(2)
