"""Lots 2B/2C/2D — éligibilité, versions de règles et dérogations

Revision ID: 0005_lots_2b_2c_2d
Revises: 0004_schema_alignment
Create Date: 2026-11-11

Migration strictement additive : aucune colonne ni aucun index existant n'est
supprimé. Les nouvelles colonnes sont nullables, donc la migration passe sur
une base déjà peuplée.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0005_lots_2b_2c_2d"
down_revision: Union[str, None] = "0004_schema_alignment"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("customers", sa.Column("residence_permit_expiry_date", sa.Date(), nullable=True))
    op.add_column(
        "customers",
        sa.Column("is_related_party", sa.Boolean(), nullable=False, server_default=sa.text("false")),
    )
    op.add_column("customers", sa.Column("related_party_group", sa.String(length=80), nullable=True))

    op.add_column("customer_employment", sa.Column("salary_domiciled_months", sa.Integer(), nullable=True))
    op.add_column("customer_employment", sa.Column("contract_end_date", sa.Date(), nullable=True))

    op.create_table(
        "rule_versions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("rule_code", sa.String(length=50), nullable=False),
        sa.Column("version", sa.String(length=20), nullable=False),
        sa.Column("label", sa.String(length=255), nullable=True),
        sa.Column("threshold_value", sa.String(length=100), nullable=False),
        sa.Column("comparison_operator", sa.String(length=10), nullable=False, server_default="<="),
        sa.Column("is_blocking", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("payload", postgresql.JSONB(), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="en_attente"),
        sa.Column("author", sa.String(length=150), nullable=False),
        sa.Column("author_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("approver", sa.String(length=150), nullable=True),
        sa.Column("approver_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("effective_date", sa.Date(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["author_id"], ["users.id"]),
        sa.ForeignKeyConstraint(["approver_id"], ["users.id"]),
    )
    op.create_index("ix_rule_versions_rule_code", "rule_versions", ["rule_code"])

    op.create_table(
        "derogations",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("loan_application_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("customer_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("rule_code", sa.String(length=50), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("dti_before_percent", sa.Numeric(6, 2), nullable=False),
        sa.Column("dti_after_percent", sa.Numeric(6, 2), nullable=False),
        sa.Column("cap_percent", sa.Numeric(6, 2), nullable=False, server_default="10"),
        sa.Column("status", sa.String(length=20), nullable=False, server_default="en_attente"),
        sa.Column("requested_by", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("requested_by_role", sa.String(length=40), nullable=True),
        sa.Column("requested_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("approved_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("decision_reason", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(["requested_by"], ["users.id"]),
        sa.ForeignKeyConstraint(["approved_by"], ["users.id"]),
    )
    op.create_index("ix_derogations_loan_application_id", "derogations", ["loan_application_id"])


def downgrade() -> None:
    op.drop_index("ix_derogations_loan_application_id", table_name="derogations")
    op.drop_table("derogations")
    op.drop_index("ix_rule_versions_rule_code", table_name="rule_versions")
    op.drop_table("rule_versions")
    op.drop_column("customer_employment", "contract_end_date")
    op.drop_column("customer_employment", "salary_domiciled_months")
    op.drop_column("customers", "related_party_group")
    op.drop_column("customers", "is_related_party")
    op.drop_column("customers", "residence_permit_expiry_date")
