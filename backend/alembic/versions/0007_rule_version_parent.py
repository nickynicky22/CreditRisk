"""Chaînage des versions de règles : rule_versions.parent_version

Revision ID: 0007_rule_version_parent
Revises: 0006_rule_versions_unique
Create Date: 2026-11-13
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0007_rule_version_parent"
down_revision: Union[str, None] = "0006_rule_versions_unique"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("rule_versions", sa.Column("parent_version", sa.String(length=20), nullable=True))


def downgrade() -> None:
    op.drop_column("rule_versions", "parent_version")
