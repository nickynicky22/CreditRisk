-- =============================================================================
-- 0001_p0_correctifs.sql — Correctifs P0 (audit d'octobre 2026)
--
-- Contenu :
--   * login_attempts          : traçage des tentatives de connexion (P0-1)
--   * loan_applications.fees_fcfa / insurance_fcfa : composantes du TAEG (P0-6)
--
-- Idempotent : rejouable sans erreur sur une base déjà migrée.
-- Exécution : psql -U <user> -d creditrisk_ai -f scripts/migrations/0001_p0_correctifs.sql
-- =============================================================================
BEGIN;

-- ---------------------------------------------------------------------------
-- P0-1 — Verrouillage de connexion / traçabilité des tentatives
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS login_attempts (
    id            BIGSERIAL PRIMARY KEY,
    email         VARCHAR(255) NOT NULL,
    ip_address    VARCHAR(45),
    success       BOOLEAN      NOT NULL DEFAULT FALSE,
    attempted_at  TIMESTAMPTZ  NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS ix_login_attempts_email ON login_attempts (email);
CREATE INDEX IF NOT EXISTS ix_login_attempts_email_attempted_at
    ON login_attempts (email, attempted_at DESC);

COMMENT ON TABLE login_attempts IS
    'Journal des tentatives de connexion — sert au verrouillage de compte et à la supervision de sécurité.';

-- Droits du rôle applicatif : cette table est créée APRÈS grants.sql, donc elle
-- n'hérite d'aucun droit existant. Sans ce bloc, le verrouillage de connexion
-- échoue en « permission denied » au premier échec d'authentification.
DO $$
BEGIN
    IF EXISTS (SELECT FROM pg_roles WHERE rolname = 'creditrisk_app') THEN
        EXECUTE 'GRANT SELECT, INSERT, UPDATE, DELETE ON login_attempts TO creditrisk_app';
        EXECUTE 'GRANT USAGE, SELECT ON SEQUENCE login_attempts_id_seq TO creditrisk_app';
    END IF;
END $$;

-- ---------------------------------------------------------------------------
-- P0-6 — Le plafond d'usure porte sur le TAEG : frais et assurance obligatoires
-- ---------------------------------------------------------------------------
ALTER TABLE loan_applications
    ADD COLUMN IF NOT EXISTS fees_fcfa      NUMERIC(14, 2) NOT NULL DEFAULT 0;
ALTER TABLE loan_applications
    ADD COLUMN IF NOT EXISTS insurance_fcfa NUMERIC(14, 2) NOT NULL DEFAULT 0;
ALTER TABLE loan_applications
    ADD COLUMN IF NOT EXISTS proposed_taeg_percent NUMERIC(5, 2);

COMMENT ON COLUMN loan_applications.fees_fcfa IS
    'Frais de dossier, commissions et frais annexes (FCFA) — inclus dans le calcul du TAEG.';
COMMENT ON COLUMN loan_applications.insurance_fcfa IS
    'Assurance emprunteur et frais obligatoires (FCFA) — inclus dans le calcul du TAEG.';
COMMENT ON COLUMN loan_applications.proposed_taeg_percent IS
    'TAEG actuariel calculé à l''instruction (frais et assurance compris).';

COMMIT;
