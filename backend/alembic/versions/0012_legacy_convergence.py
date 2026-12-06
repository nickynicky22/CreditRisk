"""Convergence de la base historique vers les modèles

Revision ID: 0012_legacy_convergence
Revises: 0011_schema_convergence
Create Date: 2026-11-20

La base d'exécution a été créée par les scripts SQL 0001-0008 avant que la
chaîne Alembic ne devienne la source unique. Elle portait encore 200 objets
absents des modèles : index ``idx_*``, commentaires, contraintes uniques
redondantes, nullabilités plus strictes et types élargis.

Cette révision aligne la base sur les modèles. Elle ne transforme aucune
donnée métier : la seule colonne supprimée
(``business_stakeholders.national_id_number``) est vide en base. Les 66
colonnes de timestamp passent de NOT NULL à NULL, conformément aux modèles.

Toutes les opérations sont idempotentes : ``IF EXISTS``, blocs ``DO``
vérifiant ``pg_constraint``/``pg_class``, ou ``ALTER ... TYPE`` déjà à la
cible. La révision est donc rejouable sur une base neuve, où elle ne fait rien.

Le downgrade est volontairement un no-op : cette convergence est terminale, les
scripts 0006-0008 sont supprimés et les objets legacy ne sont plus une cible
supportée. Un downgrade vers 0011 laisse le schéma convergé ; il ne restaure
pas les index, commentaires et contraintes historiques.
"""
from typing import Sequence, Union

from alembic import op

revision: str = "0012_legacy_convergence"
down_revision: Union[str, None] = "0011_schema_convergence"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

LEGACY_INDEXES = ('idx_balances_account_date',
 'idx_account_incidents_account',
 'idx_accounts_customer',
 'idx_stress_affordability',
 'idx_alt_data_customer',
 'idx_aml_alerts_customer',
 'ix_status_transitions_application',
 'idx_audit_record',
 'idx_business_financials_customer',
 'idx_stakeholders_customer',
 'idx_coborrowers_application',
 'idx_collateral_application',
 'idx_bic_accounts_report',
 'idx_bic_inquiries_customer',
 'idx_bic_reports_customer',
 'idx_decisions_application',
 'idx_scores_application',
 'idx_addresses_customer',
 'idx_assets_customer',
 'idx_behavioral_scores_customer',
 'idx_identification_customer',
 'uq_identification_document',
 'idx_liabilities_customer',
 'idx_temporal_features_customer',
 'idx_customers_number',
 'idx_customers_type',
 'idx_data_quality_table',
 'idx_steps_application',
 'idx_reasons_decision',
 'idx_documents_application',
 'idx_documents_customer',
 'idx_ead_application',
 'idx_fairness_model_version',
 'idx_fraud_alerts_customer',
 'idx_guarantors_application',
 'idx_kyc_checks_customer',
 'idx_lgd_application',
 'idx_applications_customer',
 'idx_applications_status',
 'idx_delinquencies_loan',
 'idx_installments_loan',
 'idx_payments_loan',
 'idx_restructuring_loan',
 'idx_loans_customer',
 'idx_loans_status',
 'ix_login_attempts_email_attempted_at',
 'idx_monitoring_model_version',
 'idx_model_predictions_application',
 'idx_model_predictions_version',
 'idx_model_versions_model',
 'idx_pd_application',
 'idx_exposures_customer',
 'idx_transactions_account_date')

LEGACY_TABLE_COMMENTS = ('account_balances',
 'affordability_assessments',
 'alternative_data_utility_payments',
 'aml_alerts',
 'application_status_transitions',
 'business_financials',
 'co_borrowers',
 'credit_bureau_inquiries',
 'credit_bureau_reports',
 'credit_pricing',
 'credit_scores',
 'customer_addresses',
 'customer_employment',
 'customer_expenses',
 'customer_household',
 'customer_identification',
 'customer_liabilities',
 'customer_temporal_features',
 'data_quality_checks',
 'decision_engine_steps',
 'decision_reasons',
 'decision_rules',
 'document_attachments',
 'expected_loss',
 'fairness_audit_results',
 'fraud_alerts',
 'geographic_risk_reference',
 'guarantors',
 'loan_delinquencies',
 'login_attempts',
 'macroeconomic_indicators',
 'model_approvals',
 'model_monitoring',
 'model_predictions',
 'model_versions',
 'pd_predictions',
 'portfolio_segments',
 'portfolio_stress_tests',
 'regulatory_capital_ratios',
 'regulatory_usury_rates',
 'sector_risk_reference')

LEGACY_COLUMN_COMMENTS = (('customer_income', 'income_gap_fcfa'),
 ('customers', 'agency'),
 ('loan_applications', 'proposed_taeg_percent'),
 ('loan_applications', 'fees_fcfa'),
 ('loan_applications', 'insurance_fcfa'),
 ('loan_applications', 'commission_fcfa'),
 ('loan_applications', 'other_fees_fcfa'),
 ('loan_applications', 'status'),
 ('loan_applications', 'usury_rate_compliant'),
 ('loan_applications', 'agency'),
 ('users', 'role'),
 ('users', 'agency'))

DROP_NOT_NULL = (('account_balances', 'created_at'),
 ('account_incidents', 'created_at'),
 ('accounts', 'created_at'),
 ('accounts', 'updated_at'),
 ('affordability_assessments', 'calculated_at'),
 ('affordability_stress_scenarios', 'created_at'),
 ('alternative_data_utility_payments', 'created_at'),
 ('aml_alerts', 'created_at'),
 ('audit_logs', 'performed_at'),
 ('business_financials', 'created_at'),
 ('business_stakeholders', 'created_at'),
 ('co_borrowers', 'created_at'),
 ('collateral', 'loan_application_id'),
 ('collateral', 'created_at'),
 ('credit_bureau_accounts', 'created_at'),
 ('credit_bureau_inquiries', 'created_at'),
 ('credit_bureau_reports', 'created_at'),
 ('credit_decisions', 'decided_at'),
 ('credit_pricing', 'created_at'),
 ('credit_scores', 'created_at'),
 ('customer_addresses', 'created_at'),
 ('customer_assets', 'created_at'),
 ('customer_behavioral_scores', 'computed_at'),
 ('customer_employment', 'updated_at'),
 ('customer_expenses', 'updated_at'),
 ('customer_household', 'updated_at'),
 ('customer_identification', 'created_at'),
 ('customer_income', 'updated_at'),
 ('customer_liabilities', 'created_at'),
 ('customer_temporal_features', 'computed_at'),
 ('customers', 'created_at'),
 ('customers', 'updated_at'),
 ('data_quality_checks', 'created_at'),
 ('decision_rules', 'created_at'),
 ('document_attachments', 'uploaded_at'),
 ('ead_predictions', 'created_at'),
 ('expected_loss', 'created_at'),
 ('fairness_audit_results', 'created_at'),
 ('fraud_alerts', 'created_at'),
 ('geographic_risk_reference', 'updated_at'),
 ('guarantors', 'created_at'),
 ('kyc_checks', 'created_at'),
 ('lgd_predictions', 'created_at'),
 ('loan_applications', 'submitted_at'),
 ('loan_applications', 'updated_at'),
 ('loan_delinquencies', 'created_at'),
 ('loan_payments', 'created_at'),
 ('loan_restructuring', 'created_at'),
 ('loans', 'created_at'),
 ('loans', 'updated_at'),
 ('macroeconomic_indicators', 'created_at'),
 ('model_approvals', 'approved_at'),
 ('model_monitoring', 'created_at'),
 ('model_predictions', 'predicted_at'),
 ('model_versions', 'created_at'),
 ('models', 'created_at'),
 ('pd_predictions', 'created_at'),
 ('portfolio_exposures', 'created_at'),
 ('portfolio_segments', 'created_at'),
 ('portfolio_stress_tests', 'run_at'),
 ('regulatory_capital_ratios', 'created_at'),
 ('regulatory_usury_rates', 'created_at'),
 ('sector_risk_reference', 'updated_at'),
 ('transactions', 'created_at'),
 ('users', 'created_at'),
 ('users', 'updated_at'))

TYPE_CHANGES = (('co_borrowers', 'own_credit_score', 'INTEGER'),
 ('credit_bureau_reports', 'bic_score', 'INTEGER'),
 ('credit_decisions', 'applied_rule_codes', 'VARCHAR[]'),
 ('geographic_risk_reference', 'local_risk_notes', 'VARCHAR'),
 ('guarantors', 'own_credit_score', 'INTEGER'),
 ('loan_restructuring', 'old_terms_summary', 'VARCHAR'),
 ('loan_restructuring', 'new_terms_summary', 'VARCHAR'),
 ('loan_restructuring', 'reason', 'VARCHAR'),
 ('regulatory_capital_ratios', 'notes', 'VARCHAR'),
 ('sector_risk_reference', 'regulatory_framework_notes', 'VARCHAR'))

DROPPED_CONSTRAINTS = (('account_balances', 'account_balances_account_id_balance_date_key'),
 ('accounts', 'uq_account_customer'),
 ('customers', 'uq_customer_client'),
 ('loan_installments', 'loan_installments_loan_id_installment_number_key'),
 ('macroeconomic_indicators', 'macroeconomic_indicators_indicator_date_key'),
 ('regulatory_capital_ratios', 'regulatory_capital_ratios_reporting_date_key'),
 ('sector_risk_reference', 'sector_risk_reference_sector_subsector_key'))

RENAMED_CONSTRAINTS = (('business_financials',
  'business_financials_customer_id_fiscal_year_key',
  'uq_business_financials_customer_year'),
 ('expected_loss', 'expected_loss_loan_application_id_key', 'uq_expected_loss_application'),
 ('model_versions', 'model_versions_model_id_version_label_key', 'uq_model_version_label'))

ADDED_UNIQUE_CONSTRAINTS = (('business_financials', 'uq_business_financials_customer_year', ('customer_id', 'fiscal_year')),
 ('customer_identification',
  'uq_identification_document',
  ('document_type', 'document_number_normalized')),
 ('expected_loss', 'uq_expected_loss_application', ('loan_application_id',)),
 ('model_versions', 'uq_model_version_label', ('model_id', 'version_label')))

ADDED_FKS = (('collateral', 'collateral_customer_id_fkey', ('customer_id',), 'customers', ('id',), 'CASCADE'),
 ('document_attachments',
  'document_attachments_verified_by_fkey',
  ('verified_by',),
  'users',
  ('id',),
  None))

DROPPED_FKS = (('loans', 'fk_loan_application'),)

DROPPED_COLUMNS = (('business_stakeholders', 'national_id_number'),)


def upgrade() -> None:
    # 1. Index historiques, sauf ceux qui portent une contrainte (base neuve).
    op.execute(
        """
        DO $$
        DECLARE
          idx text;
          legacy text[] := ARRAY[
                'idx_balances_account_date',
                'idx_account_incidents_account',
                'idx_accounts_customer',
                'idx_stress_affordability',
                'idx_alt_data_customer',
                'idx_aml_alerts_customer',
                'ix_status_transitions_application',
                'idx_audit_record',
                'idx_business_financials_customer',
                'idx_stakeholders_customer',
                'idx_coborrowers_application',
                'idx_collateral_application',
                'idx_bic_accounts_report',
                'idx_bic_inquiries_customer',
                'idx_bic_reports_customer',
                'idx_decisions_application',
                'idx_scores_application',
                'idx_addresses_customer',
                'idx_assets_customer',
                'idx_behavioral_scores_customer',
                'idx_identification_customer',
                'uq_identification_document',
                'idx_liabilities_customer',
                'idx_temporal_features_customer',
                'idx_customers_number',
                'idx_customers_type',
                'idx_data_quality_table',
                'idx_steps_application',
                'idx_reasons_decision',
                'idx_documents_application',
                'idx_documents_customer',
                'idx_ead_application',
                'idx_fairness_model_version',
                'idx_fraud_alerts_customer',
                'idx_guarantors_application',
                'idx_kyc_checks_customer',
                'idx_lgd_application',
                'idx_applications_customer',
                'idx_applications_status',
                'idx_delinquencies_loan',
                'idx_installments_loan',
                'idx_payments_loan',
                'idx_restructuring_loan',
                'idx_loans_customer',
                'idx_loans_status',
                'ix_login_attempts_email_attempted_at',
                'idx_monitoring_model_version',
                'idx_model_predictions_application',
                'idx_model_predictions_version',
                'idx_model_versions_model',
                'idx_pd_application',
                'idx_exposures_customer',
                'idx_transactions_account_date'
          ];
        BEGIN
          FOREACH idx IN ARRAY legacy LOOP
            IF EXISTS (
              SELECT 1
                FROM pg_class c
                JOIN pg_namespace n ON n.oid = c.relnamespace
               WHERE n.nspname = current_schema()
                 AND c.relname = idx
                 AND c.relkind = 'i'
                 AND NOT EXISTS (
                   SELECT 1 FROM pg_constraint con WHERE con.conindid = c.oid
                 )
            ) THEN
              EXECUTE 'DROP INDEX ' || quote_ident(current_schema()) || '.' || quote_ident(idx);
            END IF;
          END LOOP;
        END $$;
        """
    )

    # 2. Contraintes uniques redondantes.
    for table, name in DROPPED_CONSTRAINTS:
        op.execute(f'ALTER TABLE "{table}" DROP CONSTRAINT IF EXISTS "{name}"')

    # 3. Contraintes équivalentes : renommage sans reconstruire l'index.
    for table, old, new in RENAMED_CONSTRAINTS:
        op.execute(
            f"""
            DO $$
            BEGIN
              IF EXISTS (
                SELECT 1 FROM pg_constraint
                 WHERE conname = '{old}' AND conrelid = '{table}'::regclass
              ) AND NOT EXISTS (
                SELECT 1 FROM pg_constraint
                 WHERE conname = '{new}' AND conrelid = '{table}'::regclass
              ) THEN
                ALTER TABLE "{table}" RENAME CONSTRAINT "{old}" TO "{new}";
              ELSIF EXISTS (
                SELECT 1 FROM pg_constraint
                 WHERE conname = '{old}' AND conrelid = '{table}'::regclass
              ) AND EXISTS (
                SELECT 1 FROM pg_constraint
                 WHERE conname = '{new}' AND conrelid = '{table}'::regclass
              ) THEN
                ALTER TABLE "{table}" DROP CONSTRAINT "{old}";
              END IF;
            END $$;
            """
        )

    # 4. Contraintes uniques attendues par les modèles.
    for table, name, columns in ADDED_UNIQUE_CONSTRAINTS:
        cols = ", ".join(f'"{c}"' for c in columns)
        op.execute(
            f"""
            DO $$
            BEGIN
              IF NOT EXISTS (
                SELECT 1 FROM pg_constraint
                 WHERE conname = '{name}' AND conrelid = '{table}'::regclass
              ) THEN
                ALTER TABLE "{table}"
                  ADD CONSTRAINT "{name}" UNIQUE ({cols});
              END IF;
            END $$;
            """
        )

    # 5. Clés étrangères.
    for table, name, columns, ref_table, ref_columns, ondelete in ADDED_FKS:
        cols = ", ".join(f'"{c}"' for c in columns)
        refs = ", ".join(f'"{c}"' for c in ref_columns)
        action = f" ON DELETE {ondelete}" if ondelete else ""
        op.execute(
            f"""
            DO $$
            BEGIN
              IF NOT EXISTS (
                SELECT 1 FROM pg_constraint
                 WHERE conname = '{name}' AND conrelid = '{table}'::regclass
              ) THEN
                ALTER TABLE "{table}"
                  ADD CONSTRAINT "{name}" FOREIGN KEY ({cols})
                  REFERENCES "{ref_table}" ({refs}){action};
              END IF;
            END $$;
            """
        )
    for table, name in DROPPED_FKS:
        op.execute(f'ALTER TABLE "{table}" DROP CONSTRAINT IF EXISTS "{name}"')

    # 6. Nullabilités : les modèles déclarent ces colonnes nullables.
    for table, column in DROP_NOT_NULL:
        op.execute(
            f'ALTER TABLE "{table}" ALTER COLUMN "{column}" DROP NOT NULL'
        )

    # 7. Types élargis ou texte sans limite.
    for table, column, target in TYPE_CHANGES:
        op.execute(
            f'ALTER TABLE "{table}" ALTER COLUMN "{column}" '
            f'TYPE {target} USING "{column}"::{target}'
        )

    # 8. Commentaires historiques retirés.
    for table in LEGACY_TABLE_COMMENTS:
        op.execute(f'COMMENT ON TABLE "{table}" IS NULL')
    for table, column in LEGACY_COLUMN_COMMENTS:
        op.execute(f'COMMENT ON COLUMN "{table}"."{column}" IS NULL')

    # 9. Colonne legacy vide.
    for table, column in DROPPED_COLUMNS:
        op.execute(f'ALTER TABLE "{table}" DROP COLUMN IF EXISTS "{column}"')


def downgrade() -> None:
    """Convergence terminale : aucun retour aux objets legacy."""
    pass
