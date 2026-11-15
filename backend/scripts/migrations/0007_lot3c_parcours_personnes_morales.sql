-- =============================================================================
-- 0007_lot3c_parcours_personnes_morales.sql — LOT 3C
--
-- Contenu :
--   1. delegation_rules     : plafonds de décision par rôle et par segment.
--   2. application_validations : double validation des dossiers d'entreprise.
--   3. Jeu de règles provisoires de la banque fictive (personnes morales) :
--        * superviseur (directeur d'agence)  : jusqu'à  20 000 000 FCFA
--        * pme_director (direction PME)      : jusqu'à 150 000 000 FCFA
--        * credit_committee (comité)         : au-delà (sans plafond)
--      Double validation obligatoire pour les trois rôles.
--
-- Aucune règle de personne physique n'est créée : les règles des deux segments
-- ne sont jamais mélangées. Les valeurs sont provisoires et portent une
-- référence d'approbation à faire viser par le comité de crédit.
--
-- Idempotent : rejouable sans erreur.
-- Descente : 0007_lot3c_parcours_personnes_morales_rollback.sql
-- =============================================================================
BEGIN;

-- ---------------------------------------------------------------------------
-- 1. Table des délégations
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS delegation_rules (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    client_type VARCHAR(20) NOT NULL DEFAULT 'personne_morale',
    role VARCHAR(40) NOT NULL,
    min_amount_fcfa NUMERIC(16, 2) NOT NULL DEFAULT 0,
    max_amount_fcfa NUMERIC(16, 2),
    requires_double_validation BOOLEAN NOT NULL DEFAULT TRUE,
    effective_from DATE NOT NULL,
    effective_to DATE,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    approval_reference VARCHAR(255),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    CONSTRAINT ck_delegation_client_type
        CHECK (client_type IN ('personne_physique', 'personne_morale')),
    CONSTRAINT ck_delegation_min_amount CHECK (min_amount_fcfa >= 0),
    CONSTRAINT ck_delegation_amount_range
        CHECK (max_amount_fcfa IS NULL OR max_amount_fcfa >= min_amount_fcfa),
    CONSTRAINT uq_delegation_type_role_from
        UNIQUE (client_type, role, effective_from)
);

COMMENT ON TABLE delegation_rules IS
    'Plafonds de décision par rôle et par segment. Aucun plafond métier n''est codé dans l''application.';

-- ---------------------------------------------------------------------------
-- 2. Double validation des dossiers d'entreprise
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS application_validations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    loan_application_id UUID NOT NULL REFERENCES loan_applications(id) ON DELETE CASCADE,
    validator_id UUID NOT NULL REFERENCES users(id),
    validation_rank SMALLINT NOT NULL,
    decision VARCHAR(30) NOT NULL,
    justification TEXT NOT NULL,
    conditions TEXT,
    delegation_rule_id UUID REFERENCES delegation_rules(id) ON DELETE SET NULL,
    delegated_amount_fcfa NUMERIC(16, 2) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    CONSTRAINT uq_application_validation_rank
        UNIQUE (loan_application_id, validation_rank),
    CONSTRAINT uq_application_validation_validator
        UNIQUE (loan_application_id, validator_id),
    CONSTRAINT ck_application_validation_rank CHECK (validation_rank IN (1, 2)),
    CONSTRAINT ck_application_validation_decision
        CHECK (decision IN ('approved', 'approved_with_conditions', 'declined')),
    CONSTRAINT ck_application_validation_amount CHECK (delegated_amount_fcfa >= 0)
);

CREATE INDEX IF NOT EXISTS ix_application_validations_application
    ON application_validations (loan_application_id);

COMMENT ON TABLE application_validations IS
    'Deux validations distinctes (rangs 1 et 2) sont exigées avant toute décision sur un dossier d''entreprise.';

-- ---------------------------------------------------------------------------
-- 3. Règles provisoires — personnes morales uniquement
-- ---------------------------------------------------------------------------
INSERT INTO delegation_rules (
    client_type, role, min_amount_fcfa, max_amount_fcfa,
    requires_double_validation, effective_from, is_active, approval_reference
)
SELECT 'personne_morale', 'supervisor', 0, 20000000,
       TRUE, DATE '2026-11-04', TRUE,
       'Hypothèses LOT 3C — directeur d''agence, à approuver par le comité de crédit'
WHERE NOT EXISTS (
    SELECT 1 FROM delegation_rules
     WHERE client_type = 'personne_morale'
       AND role = 'supervisor'
       AND effective_from = DATE '2026-11-04'
);

INSERT INTO delegation_rules (
    client_type, role, min_amount_fcfa, max_amount_fcfa,
    requires_double_validation, effective_from, is_active, approval_reference
)
SELECT 'personne_morale', 'pme_director', 0, 150000000,
       TRUE, DATE '2026-11-04', TRUE,
       'Hypothèses LOT 3C — direction PME, à approuver par le comité de crédit'
WHERE NOT EXISTS (
    SELECT 1 FROM delegation_rules
     WHERE client_type = 'personne_morale'
       AND role = 'pme_director'
       AND effective_from = DATE '2026-11-04'
);

INSERT INTO delegation_rules (
    client_type, role, min_amount_fcfa, max_amount_fcfa,
    requires_double_validation, effective_from, is_active, approval_reference
)
SELECT 'personne_morale', 'credit_committee', 0, NULL,
       TRUE, DATE '2026-11-04', TRUE,
       'Hypothèses LOT 3C — comité de crédit, à approuver'
WHERE NOT EXISTS (
    SELECT 1 FROM delegation_rules
     WHERE client_type = 'personne_morale'
       AND role = 'credit_committee'
       AND effective_from = DATE '2026-11-04'
);

-- Le compte applicatif n'a pas de droit DDL : ces tables, créées après
-- grants.sql, doivent recevoir explicitement leurs droits.
DO $$
BEGIN
    IF EXISTS (SELECT FROM pg_roles WHERE rolname = 'creditrisk_app') THEN
        EXECUTE 'GRANT SELECT, INSERT, UPDATE, DELETE ON delegation_rules TO creditrisk_app';
        EXECUTE 'GRANT SELECT, INSERT, UPDATE, DELETE ON application_validations TO creditrisk_app';
    END IF;
END $$;

COMMIT;
