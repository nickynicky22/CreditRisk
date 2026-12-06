"""Séquence d'audit et colonnes de décision manquantes

Revision ID: 0013_audit_chain_sequence
Revises: 0012_legacy_convergence
Create Date: 2026-12-06

Deux écarts entre la chaîne Alembic et les modèles sont corrigés ici.

1. ``audit_logs_chain_seq`` n'était créée par aucune migration. La séquence
   n'existait que dans le schéma de test, créée à la main : en exécution, le
   ``nextval`` échouait, puis l'erreur PostgreSQL annulait toute la transaction
   appelante. Une connexion pouvait alors répondre 200 sans que la session soit
   enregistrée. La séquence est créée si elle manque et recalée sur la tête de
   chaîne existante.
2. ``credit_decisions.notification_sent_at`` et ``credit_decisions.deadline``
   existaient dans le modèle (bloc E) sans migration.

Les opérations sont idempotentes. Le downgrade retire les deux colonnes ; il
conserve la séquence, qui peut déjà avoir servi à chaîner des entrées.
"""
from typing import Sequence, Union

from alembic import op

revision: str = "0013_audit_chain_sequence"
down_revision: Union[str, None] = "0012_legacy_convergence"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        """
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1
                FROM pg_class c
                JOIN pg_namespace n ON n.oid = c.relnamespace
                WHERE c.relkind = 'S'
                  AND c.relname = 'audit_logs_chain_seq'
                  AND n.nspname = current_schema()
            ) THEN
                EXECUTE 'CREATE SEQUENCE audit_logs_chain_seq';
            END IF;
        END $$;
        """
    )
    op.execute(
        """
        DO $$
        DECLARE
            max_seq bigint;
            last_seq bigint;
        BEGIN
            SELECT COALESCE(MAX(chain_sequence), 0) INTO max_seq FROM audit_logs;
            IF max_seq > 0 THEN
                SELECT last_value INTO last_seq FROM audit_logs_chain_seq;
                IF last_seq < max_seq THEN
                    PERFORM setval('audit_logs_chain_seq', max_seq, true);
                END IF;
            END IF;
        END $$;
        """
    )
    op.execute(
        "ALTER TABLE credit_decisions "
        "ADD COLUMN IF NOT EXISTS notification_sent_at TIMESTAMP WITH TIME ZONE"
    )
    op.execute(
        "ALTER TABLE credit_decisions "
        "ADD COLUMN IF NOT EXISTS deadline TIMESTAMP WITH TIME ZONE"
    )


def downgrade() -> None:
    op.execute("ALTER TABLE credit_decisions DROP COLUMN IF EXISTS deadline")
    op.execute(
        "ALTER TABLE credit_decisions DROP COLUMN IF EXISTS notification_sent_at"
    )
