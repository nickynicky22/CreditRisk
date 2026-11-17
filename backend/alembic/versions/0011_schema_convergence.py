"""Convergence du schéma Alembic avec les modèles

Revision ID: 0011_schema_convergence
Revises: 0010_lot2b_affordability
Create Date: 2026-11-17

La base neuve construite par ``alembic upgrade head`` contenait déjà les 76
tables, mais il restait 16 objets présents en base et absents des modèles :

* 15 index créés par les révisions 0002/0003 et jamais déclarés dans les
  modèles ;
* ``collateral.expiry_date``, colonne historique conservée en base.

Cette révision ne fait qu'ajouter ces objets, de façon idempotente : elle est
donc rejouable sur une base déjà en 0010 et sur une base neuve. Aucune donnée
n'est modifiée.

Les scripts SQL 0006 à 0008 restent des documents historiques : leurs tables et
colonnes sont déjà présentes dans la chaîne Alembic. Ils ne sont plus exécutés
par l'installation.
"""
from typing import Sequence, Union

from alembic import op

revision: str = "0011_schema_convergence"
down_revision: Union[str, None] = "0010_lot2b_affordability"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# (nom, table, colonnes) — noms exacts déjà produits par la chaîne 0002/0003
# ou créés par les scripts historiques, et désormais déclarés dans les modèles.
INDEXES: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    ("ix_customers_agency_created", "customers", ("agency", "created_at")),
    ("ix_customers_created_at_id", "customers", ("created_at", "id")),
    ("ix_customers_type_segment", "customers", ("client_type", "segment")),
    (
        "ix_loan_applications_agency_submitted",
        "loan_applications",
        ("agency", "submitted_at"),
    ),
    ("ix_loan_applications_customer_id", "loan_applications", ("customer_id",)),
    (
        "ix_loan_applications_status_submitted",
        "loan_applications",
        ("status", "submitted_at"),
    ),
    (
        "ix_loan_applications_submitted_at_id",
        "loan_applications",
        ("submitted_at", "id"),
    ),
    (
        "ix_status_transitions_app_occurred",
        "application_status_transitions",
        ("loan_application_id", "occurred_at"),
    ),
    ("ix_loans_customer_id", "loans", ("customer_id",)),
    ("ix_credit_scores_application", "credit_scores", ("loan_application_id",)),
    ("ix_fraud_alerts_status", "fraud_alerts", ("status",)),
    (
        "ix_login_attempts_email_attempted",
        "login_attempts",
        ("email", "attempted_at"),
    ),
    ("ix_users_created_at", "users", ("created_at",)),
    ("ix_audit_logs_performed_at", "audit_logs", ("performed_at",)),
    ("ix_audit_logs_record", "audit_logs", ("table_name", "record_id")),
)


def upgrade() -> None:
    op.execute("ALTER TABLE collateral ADD COLUMN IF NOT EXISTS expiry_date DATE")
    for name, table, columns in INDEXES:
        op.execute(
            f'CREATE INDEX IF NOT EXISTS "{name}" '
            f'ON "{table}" ({", ".join(columns)})'
        )


def downgrade() -> None:
    # Aucun retrait : ces index et cette colonne appartiennent aux révisions
    # antérieures (0002/0003 pour les index, schéma initial pour expiry_date).
    # Cette révision ne fait que les créer lorsqu'ils manquent sur une base
    # héritée ; les supprimer ici casserait la descente de 0003, qui les possède.
    pass
