"""Vocabulaire des actions du journal d'audit

Revision ID: 0014_audit_action_vocabulary
Revises: 0013_audit_chain_sequence
Create Date: 2026-12-06

La contrainte ``audit_logs_action_check`` de la base historique n'acceptait pas
cinq actions écrites par les blocs E et F : ``ALERT_DEADLINE``,
``CLIENT_NOTIFICATION``, ``NOTIFY_DECISION``, ``UPDATE_USER`` et
``EXPORT_DOSSIER``. Toute écriture concernée échouait, puis annulait la
transaction de l'appelant (export d'un dossier, mise à jour d'un compte,
notification d'une décision).

La contrainte est remplacée par la liste complète, sans retirer aucune action
existante. Le downgrade restaure la liste antérieure ; il échoue si des lignes
utilisent déjà une action ajoutée, ce qui force une décision explicite.
"""
from typing import Sequence, Union

from alembic import op

revision: str = "0014_audit_action_vocabulary"
down_revision: Union[str, None] = "0013_audit_chain_sequence"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

ACTIONS_BLOC_E = (
    "ALERT_DEADLINE",
    "CLIENT_NOTIFICATION",
    "NOTIFY_DECISION",
    "UPDATE_USER",
    "EXPORT_DOSSIER",
)

ACTIONS_HISTORIQUES = (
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


def _apply(actions: tuple[str, ...]) -> None:
    values = ", ".join(f"'{action}'" for action in actions)
    op.execute("ALTER TABLE audit_logs DROP CONSTRAINT IF EXISTS audit_logs_action_check")
    op.execute(
        "ALTER TABLE audit_logs ADD CONSTRAINT audit_logs_action_check "
        f"CHECK (action IN ({values}))"
    )


def upgrade() -> None:
    _apply(ACTIONS_HISTORIQUES + ACTIONS_BLOC_E)


def downgrade() -> None:
    _apply(ACTIONS_HISTORIQUES)
