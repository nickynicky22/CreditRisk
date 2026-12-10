"""Notifications internes

Revision ID: 0015_internal_notifications
Revises: 0014_audit_action_vocabulary
Create Date: 2026-12-10

Étape 3.6.3 : une notification par compte, marquée lue à la demande. La table
ne contient ni identité de client ni pièce justificative.
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0015_internal_notifications"
down_revision: Union[str, None] = "0014_audit_action_vocabulary"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "internal_notifications",
        sa.Column("id", sa.BigInteger(), primary_key=True),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("notification_type", sa.String(length=50), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("link", sa.String(length=255), nullable=True),
        sa.Column("read_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True),
            server_default=sa.func.now(), nullable=False,
        ),
    )
    op.create_index(
        "ix_internal_notifications_user_id", "internal_notifications", ["user_id"]
    )
    op.create_index(
        "ix_internal_notifications_user_unread",
        "internal_notifications",
        ["user_id", "read_at", "created_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_internal_notifications_user_unread", table_name="internal_notifications")
    op.drop_index("ix_internal_notifications_user_id", table_name="internal_notifications")
    op.drop_table("internal_notifications")
