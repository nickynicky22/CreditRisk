-- =============================================================================
-- 0006_lot3a_personnes_morales_rollback.sql
-- Annulation de 0006_lot3a_personnes_morales.sql
--
-- ATTENTION : la descente supprime les quatre tables du Lot 3A et donc leurs
-- données (représentants, états financiers, top clients, engagements). Les
-- fiches clients, dossiers, garanties et justificatifs existants sont conservés.
-- Si les données Lot 3A doivent être archivées, les copier dans un schéma de
-- sauvegarde AVANT d'exécuter ce script.
-- =============================================================================
BEGIN;

-- 1. Justificatifs : suppression du cycle de vie ajouté
ALTER TABLE document_attachments DROP CONSTRAINT IF EXISTS ck_document_rejected;
ALTER TABLE document_attachments DROP CONSTRAINT IF EXISTS ck_document_verified;
ALTER TABLE document_attachments DROP CONSTRAINT IF EXISTS ck_document_attachments_status;
ALTER TABLE document_attachments DROP COLUMN IF EXISTS verified_at;
ALTER TABLE document_attachments DROP COLUMN IF EXISTS verified_by;
ALTER TABLE document_attachments DROP COLUMN IF EXISTS expiry_date;
ALTER TABLE document_attachments DROP COLUMN IF EXISTS verification_notes;
ALTER TABLE document_attachments DROP COLUMN IF EXISTS status;

-- 2. Garanties : suppression des colonnes et contraintes Lot 3A
ALTER TABLE collateral DROP CONSTRAINT IF EXISTS ck_collateral_lien_rank;
ALTER TABLE collateral DROP CONSTRAINT IF EXISTS ck_collateral_retention_rate;
ALTER TABLE collateral DROP CONSTRAINT IF EXISTS fk_collateral_customer;
ALTER TABLE collateral DROP COLUMN IF EXISTS retention_rate_percent;
ALTER TABLE collateral DROP COLUMN IF EXISTS estimated_value_fcfa;

-- La colonne redevient obligatoire : une garantie saisie au niveau de la fiche
-- entreprise doit d'abord être rattachée à un dossier. On refuse plutôt que de
-- supprimer silencieusement des données.
DO $$
BEGIN
    IF EXISTS (SELECT 1 FROM collateral WHERE loan_application_id IS NULL) THEN
        RAISE EXCEPTION
            'Rollback impossible : des garanties ne sont rattachées à aucun dossier. Rattachez-les à un dossier de prêt ou supprimez-les avant la descente.';
    END IF;
    ALTER TABLE collateral ALTER COLUMN loan_application_id SET NOT NULL;
END $$;

-- 3. Tables créées par le Lot 3A
DROP TABLE IF EXISTS company_commitments;
DROP TABLE IF EXISTS company_top_clients;
DROP TABLE IF EXISTS business_financials;
DROP TABLE IF EXISTS business_stakeholders;

-- 4. Type d'emprunteur et unicité RCCM / NIF
ALTER TABLE customers DROP CONSTRAINT IF EXISTS ck_customers_segment_type;
ALTER TABLE customers DROP CONSTRAINT IF EXISTS ck_customers_client_type;
DROP INDEX IF EXISTS uq_customers_tax_id;
DROP INDEX IF EXISTS uq_customers_rccm;
ALTER TABLE customers DROP COLUMN IF EXISTS tax_id_dgi_normalized;
ALTER TABLE customers DROP COLUMN IF EXISTS rccm_number_normalized;

COMMIT;
