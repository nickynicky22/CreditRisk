"""LOT 5B — politique de mot de passe."""

from fastapi import HTTPException, status

from app.config import settings


def validate_password_strength(password: str) -> None:
    minimum = max(12, int(getattr(settings, "password_min_length", 12) or 12))
    if password is None or len(password) < minimum:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Le mot de passe doit contenir au moins {minimum} caractères.",
        )
