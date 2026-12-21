"""Supprimer la contrainte héritée users_role_check

Revision ID: 0016_drop_legacy_role_check
Revises: 0015_internal_notifications
Create Date: 2026-12-21

Les bases créées avant Alembic portent une contrainte CHECK sur users.role qui
n'autorise que cinq rôles (admin, analyst, credit_committee, compliance_officer,
auditor). L'application gère désormais aussi supervisor, pme_director,
back_office, risques, controle_interne et direction : la création ou la
modification de ces comptes échouait sur ces bases. Le modèle et les migrations
ne définissent aucune contrainte sur users.role ; on retire donc la contrainte
héritée si elle existe (sans effet sur une base créée par Alembic).
"""
from typing import Sequence, Union

from alembic import op

revision: str = "0016_drop_legacy_role_check"
down_revision: Union[str, None] = "0015_internal_notifications"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("ALTER TABLE users DROP CONSTRAINT IF EXISTS users_role_check")


def downgrade() -> None:
    # La contrainte héritée n'est pas recréée : elle bloquerait les rôles
    # métier gérés par l'application.
    pass
