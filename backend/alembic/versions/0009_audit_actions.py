"""Aligner les actions autorisées du journal d'audit sur le code

Revision ID: 0009_audit_actions
Revises: 0008_rule_version_trace
Create Date: 2026-11-13
"""
from typing import Sequence, Union

from alembic import op

revision: str = "0009_audit_actions"
down_revision: Union[str, None] = "0008_rule_version_trace"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Toutes les actions écrites par app.services.audit / les routeurs.
ACTIONS = (
    "INSERT",
    "UPDATE",
    "DELETE",
    "DECISION",
    "MODEL_APPROVAL",
    "CONSULTATION",
    "LOGIN",
    "SSO_LOGIN",
    "APPROVE",
    "STATUS_CHANGE",
    "COMPANY_VALIDATION",
    "GUARANTEE_VALIDATION",
    "KNOWLEDGE_UPDATE",
    "REPAYMENT_UPDATE",
    "EXPORT",
    "DELAI_DEPASSE",
    "AI_CONTRADICTION",
)

LEGACY_ACTIONS = ("INSERT", "UPDATE", "DELETE", "DECISION", "MODEL_APPROVAL")


def _actions_sql(actions: tuple[str, ...]) -> str:
    return ", ".join(f"'{action}'" for action in actions)


def upgrade() -> None:
    op.execute("ALTER TABLE audit_logs DROP CONSTRAINT IF EXISTS audit_logs_action_check")
    op.create_check_constraint(
        "audit_logs_action_check",
        "audit_logs",
        f"action IN ({_actions_sql(ACTIONS)})",
    )


def downgrade() -> None:
    op.execute("ALTER TABLE audit_logs DROP CONSTRAINT IF EXISTS audit_logs_action_check")
    op.create_check_constraint(
        "audit_logs_action_check",
        "audit_logs",
        f"action IN ({_actions_sql(LEGACY_ACTIONS)})",
    )
