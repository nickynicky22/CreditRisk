"""Commande de vérification d'intégrité du journal d'audit (LOT 5B).

Usage:
  cd backend && python -m scripts.verify_audit_integrity
  cd backend && python scripts/verify_audit_integrity.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.database import SessionLocal  # noqa: E402
from app.services.audit import verify_audit_chain  # noqa: E402


def main() -> int:
    db = SessionLocal()
    try:
        report = verify_audit_chain(db)
    finally:
        db.close()
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report.get("ok") else 2


if __name__ == "__main__":
    raise SystemExit(main())
