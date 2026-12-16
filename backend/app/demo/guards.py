"""Gardes serveur propres au mode démonstration."""
from fastapi import HTTPException, Request, status

_DENIED_DETAIL = (
    "Action indisponible en mode démonstration. "
    "Quittez la démonstration pour utiliser les fonctions réservées aux comptes réels."
)


def deny_in_demo(request: Request) -> None:
    """Refuse l'accès (403) lorsqu'une session de démonstration est active.

    S'utilise comme dépendance de route. La session est résolue par le
    middleware ``demo_mode_middleware`` avant l'exécution du routeur.
    """
    if getattr(request.state, "demo_session", None) is not None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=_DENIED_DETAIL,
        )
