"""Retirer les colonnes liées à l'IA de credit_scores

Revision ID: 0017_remove_ai_columns
Revises: 0016_drop_legacy_role_check
Create Date: 2026-12-22

L'application ne comporte plus de fonctionnalité d'IA (ni explication assistée,
ni scoring IA). Les colonnes ``ai_model_used`` et ``raw_ai_response`` de la
table ``credit_scores`` ne sont plus utilisées et sont supprimées. Les bases
existantes reçoivent la même modification.
"""
from typing import Sequence, Union

from alembic import op

revision: str = "0017_remove_ai_columns"
down_revision: Union[str, None] = "0016_drop_legacy_role_check"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.drop_column("credit_scores", "ai_model_used")
    op.drop_column("credit_scores", "raw_ai_response")


def downgrade() -> None:
    from sqlalchemy import Column, String, JSON
    from sqlalchemy.dialects import postgresql

    op.add_column("credit_scores", Column("ai_model_used", String(50), nullable=False, server_default="rule_based_v1"))
    op.add_column("credit_scores", Column("raw_ai_response", postgresql.JSONB(), nullable=True))
