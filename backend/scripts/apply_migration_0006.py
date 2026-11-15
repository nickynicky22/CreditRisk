import os
import sys

backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(backend_dir)
sys.path.insert(0, backend_dir)

from app.database import engine

def main():
    migration_file = os.path.join(backend_dir, "scripts", "migrations", "0006_lot3a_personnes_morales.sql")
    print(f"Application de la migration {migration_file}...")
    with open(migration_file, "r", encoding="utf-8") as f:
        sql = f.read()

    raw = engine.raw_connection()
    try:
        cur = raw.cursor()
        cur.execute(sql)
        raw.commit()
        print("Migration 0006_lot3a_personnes_morales appliquée avec succès !")
    except Exception as e:
        raw.rollback()
        print(f"Erreur lors de la migration : {e}")
        sys.exit(1)
    finally:
        raw.close()

if __name__ == "__main__":
    main()
