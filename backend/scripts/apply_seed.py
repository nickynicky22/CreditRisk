"""Applique le seed des tables de référence (LOT 5).

Utilisé par la CI et par le compose de test, après ``alembic upgrade head``.
Le fichier ne contient que des tables de référence : aucune donnée client.
"""
from __future__ import annotations

import sys
from pathlib import Path

# Le script est lancé depuis la racine du backend (`python scripts/apply_seed.py`),
# mais Python place le dossier du script — et non le répertoire courant — en tête
# de sys.path. Sans cet ajout, `import app` échoue dans la CI et dans le compose
# de test, alors que le même script fonctionne en `python -m`.
BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.database import engine  # noqa: E402

SEED_PATH = Path(__file__).resolve().parent / "seeds" / "reference_data.sql"


def main() -> None:
    sql = SEED_PATH.read_text(encoding="utf-8")
    raw = engine.raw_connection()
    try:
        raw.autocommit = True
        cursor = raw.cursor()
        try:
            cursor.execute(sql)
        finally:
            cursor.close()
    finally:
        raw.close()
    print(f"Seed appliqué : {SEED_PATH.name}")


if __name__ == "__main__":
    main()
