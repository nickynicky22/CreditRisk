"""Aligner le schéma sur les modèles (lots 2C-4B)

Revision ID: 0004_schema_alignment
Revises: 0003_lot5_ordre_listes
Create Date: 2026-11-11

Les fonctionnalités des lots 2 à 4B ont ajouté des tables et des colonnes
directement dans les modèles ; la chaîne Alembic ne les connaissait pas. Sur
une base neuve montée par ``alembic upgrade head``, l'application échouait donc
dès la première requête (``client_knowledge_status``, consentement, bureau de
crédit, sessions, résultats observés...).

Cette révision comble uniquement cet écart :

* création de ``auth_sessions`` et ``observed_results`` ;
* ajout des colonnes manquantes, avec une valeur par défaut côté serveur pour
  celles qui sont ``NOT NULL`` afin que la migration passe aussi sur une base
  déjà peuplée ;
* aucun index des révisions 0002/0003 n'est retiré et aucune colonne existante
  (``collateral.expiry_date``) n'est supprimée : cette révision ne détruit rien.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = '0004_schema_alignment'
down_revision: Union[str, None] = '0003_lot5_ordre_listes'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'auth_sessions',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('user_id', sa.UUID(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('last_seen_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('revoked_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('revoke_reason', sa.String(length=120), nullable=True),
        sa.Column('ip_hint', sa.String(length=64), nullable=True),
        sa.ForeignKeyConstraint(['user_id'], ['users.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_auth_sessions_user_id'), 'auth_sessions', ['user_id'], unique=False)

    op.create_table(
        'observed_results',
        sa.Column('id', sa.UUID(), nullable=False),
        sa.Column('loan_application_id', sa.UUID(), nullable=False),
        sa.Column('customer_id', sa.UUID(), nullable=False),
        sa.Column('observed_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.Column('observation_type', sa.String(length=30), nullable=False),
        sa.Column('outcome', sa.String(length=50), nullable=False),
        sa.Column('amount_fcfa', sa.Numeric(precision=14, scale=2), nullable=True),
        sa.Column('days_late', sa.SmallInteger(), nullable=True),
        sa.Column('credit_id', sa.UUID(), nullable=True),
        sa.Column('recorded_by', sa.UUID(), nullable=True),
        sa.Column('reason', sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(
            ['loan_application_id', 'customer_id'],
            ['loan_applications.id', 'loan_applications.customer_id'],
            ondelete='CASCADE',
        ),
        sa.ForeignKeyConstraint(['recorded_by'], ['users.id'], ),
        sa.PrimaryKeyConstraint('id'),
    )

    # LOT 5 — chaîne d'audit inaltérable
    op.add_column('audit_logs', sa.Column('chain_sequence', sa.BigInteger(), nullable=True))
    op.add_column('audit_logs', sa.Column('prev_hash', sa.String(length=64), nullable=True))
    op.add_column('audit_logs', sa.Column('entry_hash', sa.String(length=64), nullable=True))
    op.create_index(op.f('ix_audit_logs_chain_sequence'), 'audit_logs', ['chain_sequence'], unique=False)
    op.create_index(op.f('ix_audit_logs_entry_hash'), 'audit_logs', ['entry_hash'], unique=False)

    # LOT 2D section D — qualités de garantie
    op.add_column('collateral', sa.Column(
        'salary_direct_debit', sa.Boolean(), server_default=sa.text('false'), nullable=False))
    op.add_column('collateral', sa.Column(
        'mandatory_insurance_fcfa', sa.Numeric(precision=14, scale=2),
        server_default=sa.text('0'), nullable=False))
    op.add_column('collateral', sa.Column('joint_guarantee_fcfa', sa.Numeric(precision=14, scale=2), nullable=True))
    op.add_column('collateral', sa.Column(
        'guarantee_beyond_10m_fcfa', sa.Boolean(), server_default=sa.text('false'), nullable=False))

    # LOT 2D section B — connaissance client
    op.add_column('customers', sa.Column(
        'client_knowledge_status', sa.String(length=30),
        server_default=sa.text("'a_complement'"), nullable=False))
    op.add_column('customers', sa.Column('client_knowledge_date', sa.Date(), nullable=True))
    op.add_column('customers', sa.Column('client_knowledge_reference', sa.String(length=100), nullable=True))

    # LOT 2C — versionnement des règles
    op.add_column('decision_rules', sa.Column(
        'version', sa.String(length=20), server_default=sa.text("'1.0'"), nullable=False))
    op.add_column('decision_rules', sa.Column(
        'date_effet', sa.Date(), server_default=sa.text('CURRENT_DATE'), nullable=False))
    op.add_column('decision_rules', sa.Column(
        'auteur', sa.String(length=100), server_default=sa.text("'system'"), nullable=False))
    op.add_column('decision_rules', sa.Column('approbateur', sa.String(length=100), nullable=True))
    op.add_column('decision_rules', sa.Column('parent_version', sa.String(length=20), nullable=True))
    op.add_column('decision_rules', sa.Column(
        'is_modifiable', sa.Boolean(), server_default=sa.text('false'), nullable=False))

    # LOT 2 — contrôle KYC (PEP / listes de sanctions)
    op.add_column('kyc_checks', sa.Column(
        'is_pep', sa.Boolean(), server_default=sa.text('false'), nullable=False))
    op.add_column('kyc_checks', sa.Column('sanctions_list_matched', sa.String(length=150), nullable=True))

    # LOT 2D — bureau de crédit et consentement ; LOT 2G — délais
    op.add_column('loan_applications', sa.Column(
        'credit_bureau_consulted', sa.Boolean(), server_default=sa.text('false'), nullable=False))
    op.add_column('loan_applications', sa.Column('credit_bureau_report_id', sa.UUID(), nullable=True))
    op.add_column('loan_applications', sa.Column(
        'credit_bureau_consultation_date', sa.DateTime(timezone=True), nullable=True))
    op.add_column('loan_applications', sa.Column(
        'credit_bureau_service_unavailable', sa.Boolean(), server_default=sa.text('false'), nullable=False))
    op.add_column('loan_applications', sa.Column(
        'consent_obtained', sa.Boolean(), server_default=sa.text('false'), nullable=False))
    op.add_column('loan_applications', sa.Column('consent_date', sa.Date(), nullable=True))
    op.add_column('loan_applications', sa.Column('consent_reference', sa.String(length=100), nullable=True))
    op.add_column('loan_applications', sa.Column(
        'data_retention_period', sa.String(length=50),
        server_default=sa.text("'standard'"), nullable=True))
    op.add_column('loan_applications', sa.Column('anonymization_date', sa.DateTime(timezone=True), nullable=True))
    op.add_column('loan_applications', sa.Column(
        'is_anonymized', sa.Boolean(), server_default=sa.text('false'), nullable=False))
    op.add_column('loan_applications', sa.Column(
        'credit_bureau_error_message', sa.String(length=255), nullable=True))
    op.add_column('loan_applications', sa.Column('delai_debut_traitement', sa.DateTime(timezone=True), nullable=True))
    op.add_column('loan_applications', sa.Column('delai_segment', sa.String(length=20), nullable=True))

    # LOT 2C — MFA, SSO et versionnement des comptes
    op.add_column('users', sa.Column('totp_secret', sa.String(length=128), nullable=True))
    op.add_column('users', sa.Column(
        'mfa_enabled', sa.Boolean(), server_default=sa.text('false'), nullable=False))
    op.add_column('users', sa.Column('mfa_confirmed_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('users', sa.Column('sso_provider', sa.String(length=50), nullable=True))
    op.add_column('users', sa.Column('sso_subject', sa.String(length=255), nullable=True))
    op.add_column('users', sa.Column('password_changed_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('users', sa.Column(
        'version', sa.String(length=20), server_default=sa.text("'1.0'"), nullable=False))
    op.add_column('users', sa.Column(
        'date_effet', sa.Date(), server_default=sa.text('CURRENT_DATE'), nullable=False))
    op.add_column('users', sa.Column(
        'auteur', sa.String(length=100), server_default=sa.text("'system'"), nullable=False))
    op.add_column('users', sa.Column('approbateur', sa.String(length=100), nullable=True))
    op.add_column('users', sa.Column('parent_version', sa.String(length=20), nullable=True))
    op.add_column('users', sa.Column(
        'is_modifiable', sa.Boolean(), server_default=sa.text('false'), nullable=False))


def downgrade() -> None:
    for column in (
        'is_modifiable', 'parent_version', 'approbateur', 'auteur',
        'date_effet', 'version', 'password_changed_at', 'sso_subject',
        'sso_provider', 'mfa_confirmed_at', 'mfa_enabled', 'totp_secret',
    ):
        op.drop_column('users', column)

    for column in (
        'delai_segment', 'delai_debut_traitement', 'credit_bureau_error_message',
        'is_anonymized', 'anonymization_date', 'data_retention_period',
        'consent_reference', 'consent_date', 'consent_obtained',
        'credit_bureau_service_unavailable', 'credit_bureau_consultation_date',
        'credit_bureau_report_id', 'credit_bureau_consulted',
    ):
        op.drop_column('loan_applications', column)

    op.drop_column('kyc_checks', 'sanctions_list_matched')
    op.drop_column('kyc_checks', 'is_pep')

    for column in (
        'is_modifiable', 'parent_version', 'approbateur', 'auteur',
        'date_effet', 'version',
    ):
        op.drop_column('decision_rules', column)

    op.drop_column('customers', 'client_knowledge_reference')
    op.drop_column('customers', 'client_knowledge_date')
    op.drop_column('customers', 'client_knowledge_status')

    for column in (
        'guarantee_beyond_10m_fcfa', 'joint_guarantee_fcfa',
        'mandatory_insurance_fcfa', 'salary_direct_debit',
    ):
        op.drop_column('collateral', column)

    op.drop_index(op.f('ix_audit_logs_entry_hash'), table_name='audit_logs')
    op.drop_index(op.f('ix_audit_logs_chain_sequence'), table_name='audit_logs')
    op.drop_column('audit_logs', 'entry_hash')
    op.drop_column('audit_logs', 'prev_hash')
    op.drop_column('audit_logs', 'chain_sequence')

    op.drop_table('observed_results')
    op.drop_index(op.f('ix_auth_sessions_user_id'), table_name='auth_sessions')
    op.drop_table('auth_sessions')
