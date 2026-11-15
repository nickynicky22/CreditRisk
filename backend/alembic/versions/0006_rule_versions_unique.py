"""Contrainte unique (rule_code, version) sur rule_versions

Revision ID: 0006_rule_versions_unique
Revises: 0005_lots_2b_2c_2d
Create Date: 2026-11-13

Deux créations concurrentes de la même version pouvaient franchir le contrôle
applicatif puis insérer deux lignes. La contrainte tranche en base.
"""
from typing import Sequence, Union

from alembic import op

revision: str = "0006_rule_versions_unique"
down_revision: Union[str, None] = "0005_lots_2b_2c_2d"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_unique_constraint(
        "uq_rule_versions_code_version",
        "rule_versions",
        ["rule_code", "version"],
    )


def downgrade() -> None:
    op.drop_constraint(
        "uq_rule_versions_code_version",
        "rule_versions",
        type_="unique",
    )
