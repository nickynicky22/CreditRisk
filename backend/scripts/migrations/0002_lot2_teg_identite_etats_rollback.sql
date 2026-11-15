-- =============================================================================
-- 0002_lot2_teg_identite_etats_rollback.sql — retour arrière du LOT 2
--
-- Retire les objets ajoutés par 0002 et rétablit le vocabulaire de statut
-- précédent. Les dossiers ne sont pas supprimés.
--
-- PERTE D'INFORMATION ASSUMÉE : le vocabulaire précédent distinguait
-- « approved_with_conditions » ; le vocabulaire canonique regroupe approuvé et
-- approuvé sous conditions dans « approuve ». Le retour arrière les écrit tous
-- deux en « approved » : les conditions restent dans credit_decisions.conditions.
--
-- Les colonnes fees_fcfa / insurance_fcfa / proposed_taeg_percent appartiennent à
-- la migration 0001 (prérequis de 0002) et sont conservées : les retirer
-- laisserait la base dans un état que le code applicatif ne sait plus lire.
--
-- Exécution : psql -U <proprietaire> -d creditrisk_ai \
--                 -f scripts/migrations/0002_lot2_teg_identite_etats_rollback.sql
-- =============================================================================
BEGIN;

-- 1. Garde-fous et journal
DROP TRIGGER IF EXISTS trg_application_status_guard ON loan_applications;
DROP FUNCTION IF EXISTS enforce_application_status_guard();
DROP TABLE IF EXISTS application_status_transitions;

-- 2. Statuts : retour au vocabulaire précédent
ALTER TABLE loan_applications DROP CONSTRAINT IF EXISTS ck_loan_applications_status;

UPDATE loan_applications
SET status = CASE status
        WHEN 'brouillon'            THEN 'submitted'
        WHEN 'incomplet'            THEN 'kyc_incomplete'
        WHEN 'en_analyse'           THEN 'submitted'
        WHEN 'en_revue'             THEN 'under_review'
        WHEN 'en_attente_validation' THEN 'manual_review'
        WHEN 'approuve'             THEN 'approved'
        WHEN 'refuse'               THEN 'declined'
        WHEN 'suspendu'             THEN 'compliance_hold'
        WHEN 'annule'               THEN 'cancelled'
        ELSE status
    END
WHERE status IN (
    'brouillon', 'incomplet', 'en_analyse', 'en_revue', 'en_attente_validation',
    'approuve', 'refuse', 'suspendu', 'annule'
);

ALTER TABLE loan_applications
    ADD CONSTRAINT loan_applications_status_check CHECK (status IN (
        'submitted', 'kyc_pending', 'fraud_review', 'bic_review', 'under_review',
        'approved', 'approved_with_conditions', 'manual_review', 'declined',
        'fraud_hold', 'compliance_hold', 'kyc_incomplete', 'cancelled'
    ));

-- 3. Colonnes ajoutées par 0002 (celles de 0001 sont conservées)
ALTER TABLE loan_applications DROP COLUMN IF EXISTS commission_fcfa;
ALTER TABLE loan_applications DROP COLUMN IF EXISTS other_fees_fcfa;

-- 4. Unicité d'identité
DROP INDEX IF EXISTS uq_identification_document;
ALTER TABLE customer_identification DROP COLUMN IF EXISTS document_number_normalized;

COMMIT;
