"""Pagination bornée des listes (LOT 5).

Le corps de réponse reste un tableau pour ne pas casser les clients existants ;
le total et la page sont exposés dans des en-têtes :

* ``X-Total-Count`` — nombre de lignes correspondant aux filtres ;
* ``X-Total-Pages`` — nombre de pages ;
* ``X-Page`` / ``X-Page-Size`` — page servie et taille demandée.

Ces en-têtes sont explicitement exposés par CORS (voir ``app.main``), sans quoi
le navigateur ne pourrait pas les lire.
"""
from __future__ import annotations

from dataclasses import dataclass

from fastapi import Query, Response

DEFAULT_PAGE_SIZE = 50
MAX_PAGE_SIZE = 200


@dataclass(frozen=True)
class Page:
    number: int
    size: int

    @property
    def offset(self) -> int:
        return (self.number - 1) * self.size


def page_params(
    page: int = Query(default=1, ge=1, description="Numéro de page, à partir de 1"),
    page_size: int = Query(
        default=DEFAULT_PAGE_SIZE,
        ge=1,
        le=MAX_PAGE_SIZE,
        description=f"Taille de page (maximum {MAX_PAGE_SIZE})",
    ),
) -> Page:
    return Page(number=page, size=page_size)


def apply_page(query, page: Page):
    """Retourne ``(lignes, total)`` pour une requête SQLAlchemy déjà filtrée.

    Le total est calculé sans tri ni limite ; l'appelant doit fournir un tri
    déterministe avant l'appel (colonne de tri puis identifiant).
    """
    total = query.order_by(None).count()
    rows = query.offset(page.offset).limit(page.size).all()
    return rows, total


def set_page_headers(response: Response, page: Page, total: int) -> None:
    total_pages = (total + page.size - 1) // page.size if total else 0
    response.headers["X-Total-Count"] = str(total)
    response.headers["X-Total-Pages"] = str(total_pages)
    response.headers["X-Page"] = str(page.number)
    response.headers["X-Page-Size"] = str(page.size)
