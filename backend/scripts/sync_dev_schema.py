"""Aligner une base existante sur les modèles, sans jamais rien supprimer.

Les bases créées avant la chaîne Alembic (ou par une version antérieure de
``create_all``) peuvent ignorer des tables et des colonnes ajoutées par les
lots suivants. Alembic ne peut pas être simplement rejoué sur une base non
vide et non versionnée ; ce script comble donc l'écart de façon additive :

* sauvegarde ``pg_dump`` avant toute modification (si l'outil est disponible) ;
* création des tables absentes (avec leurs index et contraintes) ;
* ajout des colonnes absentes, avec une valeur par défaut pour les colonnes
  ``NOT NULL`` afin que l'opération passe sur des lignes existantes ;
* création des index manquants déclarés sur les modèles ;
* restitution des droits au compte applicatif sur les objets créés ;
* marquage de la base à la révision Alembic de tête, une fois la parité
  modèle/schéma constatée.

Aucune colonne ni table existante n'est supprimée : les colonnes héritées
(``collateral.expiry_date``, ``business_stakeholders.national_id_number``)
restent en place, sans effet sur l'application.

Le compte applicatif n'ayant aucun droit DDL, l'application réelle des
changements demande le propriétaire de la base. Le mot de passe est saisi une
seule fois, n'est jamais écrit sur le disque, et n'est utilisé que pour la
connexion d'administration et la sauvegarde.

Usage (depuis ``backend``) ::

    ./venv/Scripts/python.exe scripts/sync_dev_schema.py --dry-run
    ./venv/Scripts/python.exe scripts/sync_dev_schema.py --admin-user postgres
"""
from __future__ import annotations

import argparse
import getpass
import glob
import os
import pathlib
import shutil
import subprocess
import sys
from datetime import datetime

# Le backend est la racine des imports `app.*`, y compris lancé depuis scripts/.
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from sqlalchemy import Boolean, Date, DateTime, Numeric, String, create_engine, inspect, text
from sqlalchemy.engine import make_url
from sqlalchemy.sql import expression

from app.database import Base, engine
import app.models  # noqa: F401  (enregistre toutes les tables)

HEAD_REVISION = "0011_schema_convergence"
APP_ROLE = engine.url.username

# Connexion utilisée pour le DDL : le compte applicatif, ou le propriétaire
# fourni par --admin-user.
_ddl_engine = engine


def _quote(name: str) -> str:
    return _ddl_engine.dialect.identifier_preparer.quote(name)


def _literal(value) -> str:
    return str(
        expression.literal(value).compile(
            dialect=_ddl_engine.dialect, compile_kwargs={"literal_binds": True}
        )
    )


def _fallback_default(column) -> str | None:
    """Valeur de repli pour une colonne NOT NULL ajoutée à des lignes existantes."""
    if column.server_default is not None:
        arg = column.server_default.arg
        return arg if isinstance(arg, str) else str(arg.compile(dialect=_ddl_engine.dialect))
    if column.default is not None:
        if column.default.is_callable:
            return "CURRENT_DATE" if isinstance(column.type, Date) and not isinstance(
                column.type, DateTime
            ) else "now()"
        return _literal(column.default.arg)
    if isinstance(column.type, Boolean):
        return "false"
    if isinstance(column.type, Numeric):
        return "0"
    if isinstance(column.type, String):
        return "''"
    if isinstance(column.type, DateTime):
        return "now()"
    if isinstance(column.type, Date):
        return "CURRENT_DATE"
    return None


def _column_ddl(column) -> str:
    parts = [_quote(column.name), column.type.compile(dialect=_ddl_engine.dialect)]
    if column.computed is not None:
        parts.append(f"GENERATED ALWAYS AS ({column.computed.sqltext}) STORED")
        return " ".join(parts)
    if not column.nullable:
        default = _fallback_default(column)
        if default is not None:
            parts.append(f"DEFAULT {default}")
        else:
            # Pas de valeur de repli sûre : la colonne est ajoutée nullable,
            # l'application fournissant toujours une valeur à l'insertion.
            print(f"  ! {column.table.name}.{column.name} NOT NULL sans défaut : ajoutée nullable")
            return " ".join(parts)
    elif column.server_default is not None:
        parts.append(f"DEFAULT {_fallback_default(column)}")
    return " ".join(parts)


def _missing_tables(inspector) -> list:
    existing = set(inspector.get_table_names())
    return [
        table for table in Base.metadata.sorted_tables if table.name not in existing
    ]


def _missing_columns(inspector, table) -> list:
    existing = {c["name"] for c in inspector.get_columns(table.name)}
    return [column for column in table.columns if column.name not in existing]


def _pg_tool(name: str) -> str | None:
    found = shutil.which(name)
    if found:
        return found
    for base in (
        r"C:\Program Files\PostgreSQL",
        r"C:\Program Files (x86)\PostgreSQL",
    ):
        candidates = sorted(glob.glob(os.path.join(base, "*", "bin", f"{name}.exe")))
        if candidates:
            return candidates[-1]
    return None


def _backup(admin_url) -> pathlib.Path | None:
    pg_dump = _pg_tool("pg_dump")
    if pg_dump is None:
        print("! pg_dump introuvable : sauvegarde ignorée")
        return None
    url = make_url(str(admin_url))
    directory = pathlib.Path(__file__).resolve().parents[2] / "backups"
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / f"{url.database}_{datetime.now():%Y%m%d_%H%M%S}.dump"
    env = os.environ.copy()
    env["PGPASSWORD"] = url.password or ""
    result = subprocess.run(
        [
            pg_dump, "--format=custom", "--compress=6", f"--file={target}",
            "-h", url.host or "localhost", "-p", str(url.port or 5432),
            "-U", url.username, "-d", url.database,
        ],
        env=env,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(f"pg_dump a échoué : {result.stderr.strip()}")
    size = target.stat().st_size
    if size < 1024:
        raise RuntimeError(f"sauvegarde suspecte ({size} octets) : arrêt")
    print(f"Sauvegarde : {target} ({size / 1024:.0f} Ko)")
    return target


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument(
        "--admin-user",
        help="rôle propriétaire appliquant le DDL (ex. postgres) ; mot de passe demandé une fois",
    )
    args = parser.parse_args()

    inspector = inspect(engine)
    tables = _missing_tables(inspector)
    columns = {
        table.name: _missing_columns(inspector, table)
        for table in Base.metadata.sorted_tables
        if table.name not in {t.name for t in tables}
    }
    columns = {name: cols for name, cols in columns.items() if cols}

    print(f"Base : {engine.url.render_as_string(hide_password=True)}")
    print(f"Tables absentes ({len(tables)}) : {[t.name for t in tables]}")
    for name, cols in columns.items():
        print(f"Colonnes absentes {name} : {[c.name for c in cols]}")

    if args.dry_run:
        print("Mode --dry-run : aucune modification.")
        return 0
    if not tables and not columns:
        print("Schéma déjà aligné : rien à faire.")
        return 0

    global _ddl_engine
    if args.admin_user:
        # Le mot de passe peut venir d'une variable d'environnement pour une
        # exécution non interactive ; sinon il est demandé une seule fois.
        password = os.environ.get("CREDITRISK_ADMIN_PASSWORD") or getpass.getpass(
            f"Mot de passe PostgreSQL pour '{args.admin_user}' (non enregistré) : "
        )
        admin_url = engine.url.set(username=args.admin_user, password=password)
        try:
            _backup(admin_url)
            _ddl_engine = create_engine(admin_url)
        except Exception as exc:
            print(f"Arrêt avant toute modification : {exc}")
            return 1
        print(f"DDL appliqué par le rôle propriétaire '{args.admin_user}'.")
    else:
        print("DDL appliqué par le compte applicatif (droits DDL requis).")

    if tables:
        Base.metadata.create_all(_ddl_engine, tables=tables, checkfirst=True)
        print(f"{len(tables)} table(s) créée(s).")

    with _ddl_engine.begin() as conn:
        for name, cols in columns.items():
            for column in cols:
                ddl = (
                    f"ALTER TABLE {_quote(name)} ADD COLUMN IF NOT EXISTS "
                    f"{_column_ddl(column)}"
                )
                conn.execute(text(ddl))
                if not column.nullable and _fallback_default(column) is not None:
                    conn.execute(
                        text(f"ALTER TABLE {_quote(name)} ALTER COLUMN {_quote(column.name)} SET NOT NULL")
                    )
                print(f"  + {name}.{column.name}")

    # Index déclarés sur les modèles et absents en base
    inspector = inspect(_ddl_engine)
    with _ddl_engine.begin() as conn:
        for table in Base.metadata.sorted_tables:
            existing = {idx["name"] for idx in inspector.get_indexes(table.name)}
            for index in table.indexes:
                if index.name not in existing:
                    columns_sql = ", ".join(_quote(c.name) for c in index.columns)
                    unique = "UNIQUE " if index.unique else ""
                    conn.execute(text(
                        f"CREATE {unique}INDEX IF NOT EXISTS {_quote(index.name)} "
                        f"ON {_quote(table.name)} ({columns_sql})"
                    ))
                    print(f"  + index {index.name}")

    # Contrôle de parité avant de marquer la base comme à jour
    inspector = inspect(_ddl_engine)
    remaining_tables = _missing_tables(inspector)
    remaining_columns = {
        table.name: [c.name for c in _missing_columns(inspector, table)]
        for table in Base.metadata.sorted_tables
        if table.name in inspector.get_table_names()
    }
    remaining_columns = {k: v for k, v in remaining_columns.items() if v}
    if remaining_tables or remaining_columns:
        print("Parité incomplète :", [t.name for t in remaining_tables], remaining_columns)
        return 1

    with _ddl_engine.begin() as conn:
        # Les objets créés par le propriétaire doivent rester accessibles au
        # compte applicatif, qui n'a que des droits de lecture/écriture.
        if args.admin_user and APP_ROLE and APP_ROLE != args.admin_user:
            conn.execute(text(
                f"GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA public "
                f"TO {_quote(APP_ROLE)}"
            ))
            conn.execute(text(
                f"GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA public TO {_quote(APP_ROLE)}"
            ))
            print(f"Droits restitués au compte applicatif '{APP_ROLE}'.")
        conn.execute(text(
            "CREATE TABLE IF NOT EXISTS alembic_version "
            "(version_num VARCHAR(32) NOT NULL PRIMARY KEY)"
        ))
        conn.execute(text("DELETE FROM alembic_version"))
        conn.execute(
            text("INSERT INTO alembic_version (version_num) VALUES (:v)"),
            {"v": HEAD_REVISION},
        )
    print(f"Schéma aligné sur les modèles ; révision Alembic marquée : {HEAD_REVISION}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
