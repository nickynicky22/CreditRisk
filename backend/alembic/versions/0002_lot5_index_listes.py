"""Index des listes et des accès fréquents — LOT 5

Revision ID: 0002_lot5_indexes
Revises: cbbfbeb72e27
Create Date: 2026-11-05

Index ajoutés pour les listes paginées (/loans, /customers), l'historique
d'un dossier et la piste d'audit. Aucun index ne remplace une contrainte
d'unicité existante.
"""
from typing import Sequence, Union

from alembic import op

revision: str = "0002_lot5_indexes"
down_revision: Union[str, None] = "cbbfbeb72e27"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


_INDEXES: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    # Listes de dossiers : filtre par statut ou agence, tri par date de dépôt.
    ("ix_loan_applications_customer_id", "loan_applications", ("customer_id",)),
    ("ix_loan_applications_status_submitted", "loan_applications", ("status", "submitted_at")),
    ("ix_loan_applications_agency_submitted", "loan_applications", ("agency", "submitted_at")),
    # Listes de clients : tri par date de création, filtre segment.
    ("ix_customers_agency_created", "customers", ("agency", "created_at")),
    ("ix_customers_type_segment", "customers", ("client_type", "segment")),
    # Détail et historique d'un dossier.
    ("ix_credit_scores_application", "credit_scores", ("loan_application_id",)),
    (
        "ix_status_transitions_app_occurred",
        "application_status_transitions",
        ("loan_application_id", "occurred_at"),
    ),
    # Piste d'audit : consultation par date ou par enregistrement.
    ("ix_audit_logs_performed_at", "audit_logs", ("performed_at",)),
    ("ix_audit_logs_record", "audit_logs", ("table_name", "record_id")),
    # Alertes et verrouillage de connexion.
    ("ix_fraud_alerts_status", "fraud_alerts", ("status",)),
    ("ix_login_attempts_email_attempted", "login_attempts", ("email", "attempted_at")),
    ("ix_loans_customer_id", "loans", ("customer_id",)),
)


def upgrade() -> None:
    for name, table, columns in _INDEXES:
        op.create_index(name, table, list(columns), unique=False)


def downgrade() -> None:
    for name, table, _columns in reversed(_INDEXES):
        op.drop_index(name, table_name=table)
