"""LOT 2B — segment de capacité de remboursement et traçabilité

Revision ID: 0010_lot2b_affordability
Revises: 0009_audit_actions
Create Date: 2026-11-15

Cette révision ajoute :
* ``customer_employment.convention_employeur`` : le référentiel prévoit un
  seuil de 0,45 pour ce profil, qui n'existait pas dans les données ;
* les colonnes de traçabilité du calcul sur ``affordability_assessments``
  (segment, revenu retenu, minimum de reste à vivre, personnes à charge,
  complétude et liste des manques).

Les instructions sont idempotentes (``IF NOT EXISTS``) pour rester applicables
à une base qui aurait déjà reçu un ajout manuel.
"""
from typing import Sequence, Union

from alembic import op

revision: str = "0010_lot2b_affordability"
down_revision: Union[str, None] = "0009_audit_actions"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


COLUMNS = (
    ("affordability_assessments", "segment", "VARCHAR(30)"),
    ("affordability_assessments", "retained_income_fcfa", "NUMERIC(14, 2)"),
    ("affordability_assessments", "minimum_living_fcfa", "NUMERIC(14, 2)"),
    ("affordability_assessments", "dependents_count", "INTEGER"),
    ("affordability_assessments", "data_complete", "BOOLEAN"),
    ("affordability_assessments", "missing_data", "JSONB"),
)


def upgrade() -> None:
    op.execute(
        "ALTER TABLE customer_employment "
        "ADD COLUMN IF NOT EXISTS convention_employeur BOOLEAN NOT NULL DEFAULT FALSE"
    )
    for table, column, sql_type in COLUMNS:
        op.execute(f"ALTER TABLE {table} ADD COLUMN IF NOT EXISTS {column} {sql_type}")


def downgrade() -> None:
    for table, column, _sql_type in reversed(COLUMNS):
        op.execute(f"ALTER TABLE {table} DROP COLUMN IF EXISTS {column}")
    op.execute("ALTER TABLE customer_employment DROP COLUMN IF EXISTS convention_employeur")
