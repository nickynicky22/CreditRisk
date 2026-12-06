"""Génère documentation/exploitation/registre_traitements.md.

Usage : cd backend && python scripts/generate_processing_register.py
"""
from pathlib import Path
import sys

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from app.services.processing_register import build_processing_register  # noqa: E402


def main() -> None:
    output = BACKEND.parent / "documentation" / "exploitation" / "registre_traitements.md"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(build_processing_register(), encoding="utf-8")
    print(f"Registre écrit : {output}")


if __name__ == "__main__":
    main()
