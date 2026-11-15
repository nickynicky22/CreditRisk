"""Index d'ordre des listes paginées — LOT 5

Revision ID: 0003_lot5_ordre_listes
Revises: 0002_lot5_indexes
Create Date: 2026-11-08

Les listes paginées trient par date décroissante puis par identifiant
(`/loans` : submitted_at, /customers : created_at, /users : created_at). Les
index de 0002 couvrent les filtres (statut, agence) mais pas ce tri global : un
utilisateur à vision globale parcourt donc toute la table et la trie à chaque
page. Les index ci-dessous suivent l'ordre demandé ; PostgreSQL les parcourt à
l'envers pour servir un ORDER BY DESC, sans index DESC dédié.

Mesures avant/après sur 5 000 dossiers : voir documentation/audit_2026/journal_lot5.md.
"""
from typing import Sequence, Union

from alembic import op

revision: str = "0003_lot5_ordre_listes"
down_revision: Union[str, None] = "0002_lot5_indexes"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


_INDEXES: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    # /loans : ORDER BY submitted_at DESC, id DESC
    ("ix_loan_applications_submitted_at_id", "loan_applications", ("submitted_at", "id")),
    # /customers : ORDER BY created_at DESC, id DESC
    ("ix_customers_created_at_id", "customers", ("created_at", "id")),
    # /users : liste des comptes, ORDER BY created_at DESC, id DESC
    ("ix_users_created_at", "users", ("created_at",)),
)


def upgrade() -> None:
    for name, table, columns in _INDEXES:
        op.create_index(name, table, list(columns), unique=False)


def downgrade() -> None:
    for name, table, _columns in reversed(_INDEXES):
        op.drop_index(name, table_name=table)
