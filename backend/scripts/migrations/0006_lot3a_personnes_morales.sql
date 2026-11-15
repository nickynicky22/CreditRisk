-- =============================================================================
-- 0006_lot3a_personnes_morales.sql — LOT 3A (Personnes morales)
--
-- Prérequis : 0001, 0002, 0003, 0004, 0005.
--
-- Contenu :
--   1. customers : type d'emprunteur explicite, normalisation RCCM/NIF et
--      unicité légale des personnes morales.
--   2. business_stakeholders : représentants légaux et bénéficiaires effectifs
--      (identité, fonction, part détenue, PPE).
--   3. business_financials : 13 agrégats SYSCOHADA par exercice, statut de
--      certification, source, et indicateur de complétude calculé.
--   4. company_top_clients : concentration du CA sur les 3 premiers clients.
--   5. company_commitments : engagements existants (créancier, solde, échéances).
--   6. collateral : valeur estimée, date d'évaluation, quotité retenue, rang.
--   7. document_attachments : statut du justificatif (reçu, vérifié, rejeté,
--      expiré), date d'expiration et traces de vérification.
--
-- Règle de migration : AUCUN backfill de valeur métier. Une valeur absente reste
-- NULL ; elle est signalée par l'API et par `is_complete`, jamais remplacée par
-- 0, 70 % ou un rang 1. Les données des particuliers ne sont pas modifiées.
--
-- Idempotent : rejouable sans erreur.
-- Descente : 0006_lot3a_personnes_morales_rollback.sql
-- =============================================================================
BEGIN;

-- ---------------------------------------------------------------------------
-- 1. Type d'emprunteur et unicité légale de l'entreprise (RCCM & NIF)
-- ---------------------------------------------------------------------------
ALTER TABLE customers
    ADD COLUMN IF NOT EXISTS rccm_number_normalized VARCHAR(80)
    GENERATED ALWAYS AS (upper(regexp_replace(coalesce(rccm_number, ''), '[^A-Za-z0-9]', '', 'g'))) STORED;

ALTER TABLE customers
    ADD COLUMN IF NOT EXISTS tax_id_dgi_normalized VARCHAR(80)
    GENERATED ALWAYS AS (upper(regexp_replace(coalesce(tax_id_dgi, ''), '[^A-Za-z0-9]', '', 'g'))) STORED;

-- Préflight : on refuse la migration si deux personnes morales partagent déjà un
-- RCCM ou un NIF. Aucune fusion automatique : la banque tranche.
DO $$
DECLARE
    doublon RECORD;
BEGIN
    SELECT rccm_number_normalized, count(*) AS n
      INTO doublon
      FROM customers
     WHERE client_type = 'personne_morale'
       AND rccm_number_normalized <> ''
     GROUP BY rccm_number_normalized
    HAVING count(*) > 1
     LIMIT 1;

    IF FOUND THEN
        RAISE EXCEPTION
            'Doublon de RCCM détecté : numéro normalisé « % » (% fiches). Fusionnez ces fiches avant la migration.',
            doublon.rccm_number_normalized, doublon.n;
    END IF;

    SELECT tax_id_dgi_normalized, count(*) AS n
      INTO doublon
      FROM customers
     WHERE client_type = 'personne_morale'
       AND tax_id_dgi_normalized <> ''
     GROUP BY tax_id_dgi_normalized
    HAVING count(*) > 1
     LIMIT 1;

    IF FOUND THEN
        RAISE EXCEPTION
            'Doublon de NIF détecté : numéro normalisé « % » (% fiches). Fusionnez ces fiches avant la migration.',
            doublon.tax_id_dgi_normalized, doublon.n;
    END IF;
END $$;

CREATE UNIQUE INDEX IF NOT EXISTS uq_customers_rccm
    ON customers (rccm_number_normalized)
    WHERE client_type = 'personne_morale' AND rccm_number_normalized <> '';

CREATE UNIQUE INDEX IF NOT EXISTS uq_customers_tax_id
    ON customers (tax_id_dgi_normalized)
    WHERE client_type = 'personne_morale' AND tax_id_dgi_normalized <> '';

-- Contraintes posées en NOT VALID : les lignes héritées ne bloquent pas la
-- migration, mais toute nouvelle écriture est contrôlée par PostgreSQL.
DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
         WHERE conname = 'ck_customers_client_type'
           AND conrelid = 'customers'::regclass
    ) THEN
        ALTER TABLE customers
            ADD CONSTRAINT ck_customers_client_type
            CHECK (client_type IN ('personne_physique', 'personne_morale')) NOT VALID;
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
         WHERE conname = 'ck_customers_segment_type'
           AND conrelid = 'customers'::regclass
    ) THEN
        ALTER TABLE customers
            ADD CONSTRAINT ck_customers_segment_type
            CHECK (
                (client_type = 'personne_physique' AND segment = 'particulier')
                OR (client_type = 'personne_morale' AND segment IN ('pme', 'entreprise'))
            ) NOT VALID;
    END IF;
END $$;

-- ---------------------------------------------------------------------------
-- 2. Représentants légaux et bénéficiaires effectifs
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS business_stakeholders (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    customer_id UUID NOT NULL REFERENCES customers(id) ON DELETE CASCADE,
    stakeholder_type VARCHAR(30) NOT NULL DEFAULT 'dirigeant',
    full_name VARCHAR(255) NOT NULL,
    id_document_type VARCHAR(30) NOT NULL DEFAULT 'cni',
    id_document_number VARCHAR(80),
    id_document_number_normalized VARCHAR(80)
        GENERATED ALWAYS AS (upper(regexp_replace(coalesce(id_document_number, ''), '[^A-Za-z0-9]', '', 'g'))) STORED,
    role_title VARCHAR(100) NOT NULL DEFAULT 'Gérant',
    is_legal_representative BOOLEAN NOT NULL DEFAULT FALSE,
    is_beneficial_owner BOOLEAN NOT NULL DEFAULT FALSE,
    ownership_percent NUMERIC(5, 2),
    is_pep BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Enrichissement d'une table préliminaire éventuelle.
ALTER TABLE business_stakeholders ADD COLUMN IF NOT EXISTS stakeholder_type VARCHAR(30) NOT NULL DEFAULT 'dirigeant';
ALTER TABLE business_stakeholders ADD COLUMN IF NOT EXISTS full_name VARCHAR(255);
ALTER TABLE business_stakeholders ADD COLUMN IF NOT EXISTS id_document_type VARCHAR(30) NOT NULL DEFAULT 'cni';
ALTER TABLE business_stakeholders ADD COLUMN IF NOT EXISTS id_document_number VARCHAR(80);
ALTER TABLE business_stakeholders ADD COLUMN IF NOT EXISTS id_document_number_normalized VARCHAR(80)
    GENERATED ALWAYS AS (upper(regexp_replace(coalesce(id_document_number, ''), '[^A-Za-z0-9]', '', 'g'))) STORED;
ALTER TABLE business_stakeholders ADD COLUMN IF NOT EXISTS role_title VARCHAR(100) NOT NULL DEFAULT 'Gérant';
ALTER TABLE business_stakeholders ADD COLUMN IF NOT EXISTS is_legal_representative BOOLEAN NOT NULL DEFAULT FALSE;
ALTER TABLE business_stakeholders ADD COLUMN IF NOT EXISTS is_beneficial_owner BOOLEAN NOT NULL DEFAULT FALSE;
ALTER TABLE business_stakeholders ADD COLUMN IF NOT EXISTS ownership_percent NUMERIC(5, 2);
ALTER TABLE business_stakeholders ADD COLUMN IF NOT EXISTS is_pep BOOLEAN NOT NULL DEFAULT FALSE;
ALTER TABLE business_stakeholders ADD COLUMN IF NOT EXISTS updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW();

-- Une part inconnue reste NULL : 0 serait une valeur inventée.
ALTER TABLE business_stakeholders ALTER COLUMN ownership_percent DROP NOT NULL;
ALTER TABLE business_stakeholders ALTER COLUMN ownership_percent DROP DEFAULT;

CREATE UNIQUE INDEX IF NOT EXISTS uq_stakeholder_document
    ON business_stakeholders (customer_id, id_document_type, id_document_number_normalized)
    WHERE id_document_number_normalized <> '';

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
         WHERE conname = 'ck_stakeholder_ownership'
           AND conrelid = 'business_stakeholders'::regclass
    ) THEN
        ALTER TABLE business_stakeholders
            ADD CONSTRAINT ck_stakeholder_ownership
            CHECK (ownership_percent IS NULL OR ownership_percent BETWEEN 0 AND 100) NOT VALID;
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
         WHERE conname = 'ck_stakeholder_type'
           AND conrelid = 'business_stakeholders'::regclass
    ) THEN
        ALTER TABLE business_stakeholders
            ADD CONSTRAINT ck_stakeholder_type
            CHECK (stakeholder_type IN ('dirigeant', 'representant_legal', 'actionnaire', 'beneficiaire_effectif', 'autre')) NOT VALID;
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
         WHERE conname = 'ck_stakeholder_role'
           AND conrelid = 'business_stakeholders'::regclass
    ) THEN
        ALTER TABLE business_stakeholders
            ADD CONSTRAINT ck_stakeholder_role
            CHECK (is_legal_representative OR is_beneficial_owner OR stakeholder_type = 'actionnaire') NOT VALID;
    END IF;
END $$;

-- ---------------------------------------------------------------------------
-- 3. États financiers par exercice (13 agrégats SYSCOHADA)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS business_financials (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    customer_id UUID NOT NULL REFERENCES customers(id) ON DELETE CASCADE,
    fiscal_year SMALLINT NOT NULL,
    closing_date DATE,
    revenue_fcfa NUMERIC(16, 2),
    ebitda_fcfa NUMERIC(16, 2),
    ebit_fcfa NUMERIC(16, 2),
    depreciation_amortization_fcfa NUMERIC(16, 2),
    financial_charges_fcfa NUMERIC(16, 2),
    net_income_fcfa NUMERIC(16, 2),
    equity_fcfa NUMERIC(16, 2),
    total_assets_fcfa NUMERIC(16, 2),
    financial_debt_fcfa NUMERIC(16, 2),
    cash_fcfa NUMERIC(16, 2),
    inventory_fcfa NUMERIC(16, 2),
    accounts_receivable_fcfa NUMERIC(16, 2),
    supplier_debt_fcfa NUMERIC(16, 2),
    certification_status VARCHAR(40),
    data_source VARCHAR(60),
    source_document VARCHAR(150),
    is_complete BOOLEAN GENERATED ALWAYS AS (
        revenue_fcfa IS NOT NULL
        AND ebitda_fcfa IS NOT NULL
        AND ebit_fcfa IS NOT NULL
        AND depreciation_amortization_fcfa IS NOT NULL
        AND financial_charges_fcfa IS NOT NULL
        AND net_income_fcfa IS NOT NULL
        AND equity_fcfa IS NOT NULL
        AND total_assets_fcfa IS NOT NULL
        AND financial_debt_fcfa IS NOT NULL
        AND cash_fcfa IS NOT NULL
        AND inventory_fcfa IS NOT NULL
        AND accounts_receivable_fcfa IS NOT NULL
        AND supplier_debt_fcfa IS NOT NULL
        AND certification_status IS NOT NULL
        AND certification_status <> ''
        AND data_source IS NOT NULL
        AND data_source <> ''
    ) STORED,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Enrichissement / mise à niveau d'une table préliminaire éventuelle.
ALTER TABLE business_financials ADD COLUMN IF NOT EXISTS closing_date DATE;
ALTER TABLE business_financials ADD COLUMN IF NOT EXISTS revenue_fcfa NUMERIC(16, 2);
ALTER TABLE business_financials ADD COLUMN IF NOT EXISTS ebitda_fcfa NUMERIC(16, 2);
ALTER TABLE business_financials ADD COLUMN IF NOT EXISTS ebit_fcfa NUMERIC(16, 2);
ALTER TABLE business_financials ADD COLUMN IF NOT EXISTS depreciation_amortization_fcfa NUMERIC(16, 2);
ALTER TABLE business_financials ADD COLUMN IF NOT EXISTS financial_charges_fcfa NUMERIC(16, 2);
ALTER TABLE business_financials ADD COLUMN IF NOT EXISTS net_income_fcfa NUMERIC(16, 2);
ALTER TABLE business_financials ADD COLUMN IF NOT EXISTS equity_fcfa NUMERIC(16, 2);
ALTER TABLE business_financials ADD COLUMN IF NOT EXISTS total_assets_fcfa NUMERIC(16, 2);
ALTER TABLE business_financials ADD COLUMN IF NOT EXISTS financial_debt_fcfa NUMERIC(16, 2);
ALTER TABLE business_financials ADD COLUMN IF NOT EXISTS cash_fcfa NUMERIC(16, 2);
ALTER TABLE business_financials ADD COLUMN IF NOT EXISTS inventory_fcfa NUMERIC(16, 2);
ALTER TABLE business_financials ADD COLUMN IF NOT EXISTS accounts_receivable_fcfa NUMERIC(16, 2);
ALTER TABLE business_financials ADD COLUMN IF NOT EXISTS supplier_debt_fcfa NUMERIC(16, 2);
ALTER TABLE business_financials ADD COLUMN IF NOT EXISTS certification_status VARCHAR(40);
ALTER TABLE business_financials ADD COLUMN IF NOT EXISTS data_source VARCHAR(60);
ALTER TABLE business_financials ADD COLUMN IF NOT EXISTS source_document VARCHAR(150);
ALTER TABLE business_financials ADD COLUMN IF NOT EXISTS is_complete BOOLEAN GENERATED ALWAYS AS (
    revenue_fcfa IS NOT NULL
    AND ebitda_fcfa IS NOT NULL
    AND ebit_fcfa IS NOT NULL
    AND depreciation_amortization_fcfa IS NOT NULL
    AND financial_charges_fcfa IS NOT NULL
    AND net_income_fcfa IS NOT NULL
    AND equity_fcfa IS NOT NULL
    AND total_assets_fcfa IS NOT NULL
    AND financial_debt_fcfa IS NOT NULL
    AND cash_fcfa IS NOT NULL
    AND inventory_fcfa IS NOT NULL
    AND accounts_receivable_fcfa IS NOT NULL
    AND supplier_debt_fcfa IS NOT NULL
    AND certification_status IS NOT NULL
    AND certification_status <> ''
    AND data_source IS NOT NULL
    AND data_source <> ''
) STORED;
ALTER TABLE business_financials ADD COLUMN IF NOT EXISTS updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW();

-- Les agrégats restent nullables : une valeur manquante doit être signalée, pas
-- remplacée. La complétude est portée par `is_complete`.
ALTER TABLE business_financials ALTER COLUMN revenue_fcfa DROP NOT NULL;
ALTER TABLE business_financials ALTER COLUMN ebitda_fcfa DROP NOT NULL;
ALTER TABLE business_financials ALTER COLUMN ebit_fcfa DROP NOT NULL;
ALTER TABLE business_financials ALTER COLUMN depreciation_amortization_fcfa DROP NOT NULL;
ALTER TABLE business_financials ALTER COLUMN depreciation_amortization_fcfa DROP DEFAULT;
ALTER TABLE business_financials ALTER COLUMN financial_charges_fcfa DROP NOT NULL;
ALTER TABLE business_financials ALTER COLUMN net_income_fcfa DROP NOT NULL;
ALTER TABLE business_financials ALTER COLUMN equity_fcfa DROP NOT NULL;
ALTER TABLE business_financials ALTER COLUMN total_assets_fcfa DROP NOT NULL;
ALTER TABLE business_financials ALTER COLUMN financial_debt_fcfa DROP NOT NULL;
ALTER TABLE business_financials ALTER COLUMN cash_fcfa DROP NOT NULL;
ALTER TABLE business_financials ALTER COLUMN inventory_fcfa DROP NOT NULL;
ALTER TABLE business_financials ALTER COLUMN accounts_receivable_fcfa DROP NOT NULL;
ALTER TABLE business_financials ALTER COLUMN supplier_debt_fcfa DROP NOT NULL;
ALTER TABLE business_financials ALTER COLUMN certification_status DROP NOT NULL;
ALTER TABLE business_financials ALTER COLUMN certification_status DROP DEFAULT;
ALTER TABLE business_financials ALTER COLUMN data_source DROP NOT NULL;
ALTER TABLE business_financials ALTER COLUMN data_source DROP DEFAULT;

CREATE UNIQUE INDEX IF NOT EXISTS uq_business_financials_customer_year
    ON business_financials (customer_id, fiscal_year);

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
         WHERE conname = 'ck_business_financials_year'
           AND conrelid = 'business_financials'::regclass
    ) THEN
        ALTER TABLE business_financials
            ADD CONSTRAINT ck_business_financials_year
            CHECK (fiscal_year BETWEEN 1900 AND 2100) NOT VALID;
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
         WHERE conname = 'ck_business_financials_certification'
           AND conrelid = 'business_financials'::regclass
    ) THEN
        ALTER TABLE business_financials
            ADD CONSTRAINT ck_business_financials_certification
            CHECK (certification_status IS NULL OR certification_status IN (
                'certifie_sans_reserve', 'certifie_avec_reserves', 'non_certifie', 'en_cours'
            )) NOT VALID;
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
         WHERE conname = 'ck_business_financials_positive'
           AND conrelid = 'business_financials'::regclass
    ) THEN
        ALTER TABLE business_financials
            ADD CONSTRAINT ck_business_financials_positive
            CHECK (
                (revenue_fcfa IS NULL OR revenue_fcfa >= 0)
                AND (depreciation_amortization_fcfa IS NULL OR depreciation_amortization_fcfa >= 0)
                AND (financial_charges_fcfa IS NULL OR financial_charges_fcfa >= 0)
                AND (total_assets_fcfa IS NULL OR total_assets_fcfa >= 0)
                AND (financial_debt_fcfa IS NULL OR financial_debt_fcfa >= 0)
                AND (cash_fcfa IS NULL OR cash_fcfa >= 0)
                AND (inventory_fcfa IS NULL OR inventory_fcfa >= 0)
                AND (accounts_receivable_fcfa IS NULL OR accounts_receivable_fcfa >= 0)
                AND (supplier_debt_fcfa IS NULL OR supplier_debt_fcfa >= 0)
            ) NOT VALID;
    END IF;
END $$;

-- ---------------------------------------------------------------------------
-- 4. Part du chiffre d'affaires des trois premiers clients
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS company_top_clients (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    customer_id UUID NOT NULL REFERENCES customers(id) ON DELETE CASCADE,
    fiscal_year SMALLINT NOT NULL,
    client_rank SMALLINT NOT NULL,
    client_name VARCHAR(200) NOT NULL,
    revenue_share_percent NUMERIC(5, 2) NOT NULL,
    sales_volume_fcfa NUMERIC(16, 2),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

ALTER TABLE company_top_clients ADD COLUMN IF NOT EXISTS sales_volume_fcfa NUMERIC(16, 2);
ALTER TABLE company_top_clients ADD COLUMN IF NOT EXISTS updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW();

CREATE UNIQUE INDEX IF NOT EXISTS uq_company_top_client_rank
    ON company_top_clients (customer_id, fiscal_year, client_rank);

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
         WHERE conname = 'ck_top_client_rank'
           AND conrelid = 'company_top_clients'::regclass
    ) THEN
        ALTER TABLE company_top_clients
            ADD CONSTRAINT ck_top_client_rank
            CHECK (client_rank IN (1, 2, 3)) NOT VALID;
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
         WHERE conname = 'ck_top_client_share'
           AND conrelid = 'company_top_clients'::regclass
    ) THEN
        ALTER TABLE company_top_clients
            ADD CONSTRAINT ck_top_client_share
            CHECK (revenue_share_percent BETWEEN 0 AND 100) NOT VALID;
    END IF;
END $$;

-- ---------------------------------------------------------------------------
-- 5. Engagements bancaires existants
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS company_commitments (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    customer_id UUID NOT NULL REFERENCES customers(id) ON DELETE CASCADE,
    loan_application_id UUID REFERENCES loan_applications(id) ON DELETE SET NULL,
    creditor_name VARCHAR(200) NOT NULL,
    commitment_type VARCHAR(40) NOT NULL,
    outstanding_balance_fcfa NUMERIC(16, 2) NOT NULL,
    installment_amount_fcfa NUMERIC(16, 2) NOT NULL,
    next_due_date DATE,
    maturity_date DATE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

ALTER TABLE company_commitments ADD COLUMN IF NOT EXISTS next_due_date DATE;
ALTER TABLE company_commitments ADD COLUMN IF NOT EXISTS updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW();

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
         WHERE conname = 'ck_commitment_outstanding'
           AND conrelid = 'company_commitments'::regclass
    ) THEN
        ALTER TABLE company_commitments
            ADD CONSTRAINT ck_commitment_outstanding
            CHECK (outstanding_balance_fcfa >= 0) NOT VALID;
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
         WHERE conname = 'ck_commitment_installment'
           AND conrelid = 'company_commitments'::regclass
    ) THEN
        ALTER TABLE company_commitments
            ADD CONSTRAINT ck_commitment_installment
            CHECK (installment_amount_fcfa >= 0) NOT VALID;
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
         WHERE conname = 'ck_commitment_dates'
           AND conrelid = 'company_commitments'::regclass
    ) THEN
        ALTER TABLE company_commitments
            ADD CONSTRAINT ck_commitment_dates
            CHECK (next_due_date IS NULL OR maturity_date IS NULL OR next_due_date <= maturity_date) NOT VALID;
    END IF;
END $$;

-- ---------------------------------------------------------------------------
-- 6. Garanties : valeur estimée, date d'évaluation, quotité retenue, rang
-- ---------------------------------------------------------------------------
ALTER TABLE collateral ADD COLUMN IF NOT EXISTS estimated_value_fcfa NUMERIC(16, 2);
ALTER TABLE collateral ADD COLUMN IF NOT EXISTS valuation_date DATE;
ALTER TABLE collateral ADD COLUMN IF NOT EXISTS retention_rate_percent NUMERIC(5, 2);
ALTER TABLE collateral ADD COLUMN IF NOT EXISTS lien_rank SMALLINT;

-- Une garantie peut être portée par la fiche entreprise, avant tout dossier.
ALTER TABLE collateral ALTER COLUMN loan_application_id DROP NOT NULL;
-- Aucune quotité ni rang par défaut : la valeur doit être saisie.
ALTER TABLE collateral ALTER COLUMN retention_rate_percent DROP NOT NULL;
ALTER TABLE collateral ALTER COLUMN retention_rate_percent DROP DEFAULT;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
         WHERE conname = 'fk_collateral_customer'
           AND conrelid = 'collateral'::regclass
    ) THEN
        ALTER TABLE collateral
            ADD CONSTRAINT fk_collateral_customer
            FOREIGN KEY (customer_id) REFERENCES customers(id) ON DELETE CASCADE NOT VALID;
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
         WHERE conname = 'ck_collateral_retention_rate'
           AND conrelid = 'collateral'::regclass
    ) THEN
        ALTER TABLE collateral
            ADD CONSTRAINT ck_collateral_retention_rate
            CHECK (retention_rate_percent IS NULL OR retention_rate_percent BETWEEN 0 AND 100) NOT VALID;
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
         WHERE conname = 'ck_collateral_lien_rank'
           AND conrelid = 'collateral'::regclass
    ) THEN
        ALTER TABLE collateral
            ADD CONSTRAINT ck_collateral_lien_rank
            CHECK (lien_rank IS NULL OR lien_rank >= 1) NOT VALID;
    END IF;
END $$;

-- ---------------------------------------------------------------------------
-- 7. Justificatifs : statut, expiration et traces de vérification
-- ---------------------------------------------------------------------------
ALTER TABLE document_attachments ADD COLUMN IF NOT EXISTS status VARCHAR(20) NOT NULL DEFAULT 'recu';
ALTER TABLE document_attachments ADD COLUMN IF NOT EXISTS verification_notes TEXT;
ALTER TABLE document_attachments ADD COLUMN IF NOT EXISTS expiry_date DATE;
ALTER TABLE document_attachments ADD COLUMN IF NOT EXISTS verified_by UUID REFERENCES users(id) ON DELETE SET NULL;
ALTER TABLE document_attachments ADD COLUMN IF NOT EXISTS verified_at TIMESTAMP WITH TIME ZONE;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
         WHERE conname = 'ck_document_attachments_status'
           AND conrelid = 'document_attachments'::regclass
    ) THEN
        ALTER TABLE document_attachments
            ADD CONSTRAINT ck_document_attachments_status
            CHECK (status IN ('recu', 'verifie', 'rejete', 'expire')) NOT VALID;
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
         WHERE conname = 'ck_document_verified'
           AND conrelid = 'document_attachments'::regclass
    ) THEN
        ALTER TABLE document_attachments
            ADD CONSTRAINT ck_document_verified
            CHECK (status <> 'verifie' OR (verified_by IS NOT NULL AND verified_at IS NOT NULL)) NOT VALID;
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
         WHERE conname = 'ck_document_rejected'
           AND conrelid = 'document_attachments'::regclass
    ) THEN
        ALTER TABLE document_attachments
            ADD CONSTRAINT ck_document_rejected
            CHECK (status <> 'rejete' OR verification_notes IS NOT NULL) NOT VALID;
    END IF;
END $$;

COMMIT;
