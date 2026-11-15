"""Tracer la version de règle appliquée par décision

Revision ID: 0008_rule_version_trace
Revises: 0007_rule_version_parent
Create Date: 2026-11-13
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0008_rule_version_trace"
down_revision: Union[str, None] = "0007_rule_version_parent"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "decision_rules",
        sa.Column("rule_version_id", postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.create_foreign_key(
        "fk_decision_rules_rule_version",
        "decision_rules",
        "rule_versions",
        ["rule_version_id"],
        ["id"],
    )
    op.add_column(
        "credit_decisions",
        sa.Column("applied_rule_versions", postgresql.JSONB(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("credit_decisions", "applied_rule_versions")
    op.drop_constraint(
        "fk_decision_rules_rule_version", "decision_rules", type_="foreignkey"
    )
    op.drop_column("decision_rules", "rule_version_id")
