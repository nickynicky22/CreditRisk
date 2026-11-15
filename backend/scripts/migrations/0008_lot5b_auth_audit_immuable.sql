-- =============================================================================
-- 0008_lot5b_auth_audit_immuable.sql — LOT 5B
--
-- Contenu :
--   1. users           : double authentification (TOTP), rattachement SSO,
--                        métadonnées de mot de passe.
--   2. auth_sessions   : sessions révocables, expiration par inactivité.
--   3. audit_logs      : chaînage d'intégrité (append-only logique).
--
-- Idempotent : rejouable sans erreur.
-- Descente : 0008_lot5b_auth_audit_immuable_rollback.sql
-- =============================================================================
BEGIN;

-- ---------------------------------------------------------------------------
-- 1. Comptes : MFA (TOTP) et SSO
-- ---------------------------------------------------------------------------
ALTER TABLE users ADD COLUMN IF NOT EXISTS totp_secret VARCHAR(128);
ALTER TABLE users ADD COLUMN IF NOT EXISTS mfa_enabled BOOLEAN NOT NULL DEFAULT FALSE;
ALTER TABLE users ADD COLUMN IF NOT EXISTS mfa_confirmed_at TIMESTAMPTZ;
ALTER TABLE users ADD COLUMN IF NOT EXISTS sso_provider VARCHAR(50);
ALTER TABLE users ADD COLUMN IF NOT EXISTS sso_subject VARCHAR(255);
ALTER TABLE users ADD COLUMN IF NOT EXISTS password_changed_at TIMESTAMPTZ;

CREATE UNIQUE INDEX IF NOT EXISTS uq_users_sso_identity
    ON users (sso_provider, sso_subject)
    WHERE sso_provider IS NOT NULL AND sso_subject IS NOT NULL;

COMMENT ON COLUMN users.totp_secret IS 'Secret TOTP (base32) pour la double authentification ; NULL si non enrôlé.';
COMMENT ON COLUMN users.mfa_enabled IS 'Double authentification confirmée et active.';
COMMENT ON COLUMN users.sso_subject IS 'Identifiant stable du sujet chez le fournisseur d''identité (SSO).';

-- ---------------------------------------------------------------------------
-- 2. Sessions révocables (inactivité + révocation)
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS auth_sessions (
    id UUID PRIMARY KEY,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    last_seen_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    expires_at TIMESTAMPTZ NOT NULL,
    revoked_at TIMESTAMPTZ,
    revoke_reason VARCHAR(120),
    ip_hint VARCHAR(64)
);

CREATE INDEX IF NOT EXISTS ix_auth_sessions_user_id ON auth_sessions (user_id);
CREATE INDEX IF NOT EXISTS ix_auth_sessions_expires_at ON auth_sessions (expires_at);
CREATE INDEX IF NOT EXISTS ix_auth_sessions_active ON auth_sessions (user_id, revoked_at, expires_at);

COMMENT ON TABLE auth_sessions IS
    'Sessions applicatives : expiration par inactivité (15 min) et révocation explicite. Le jeton porte l''identifiant de session (jti).';

-- ---------------------------------------------------------------------------
-- 3. Journal d'audit non modifiable (chaînage)
-- ---------------------------------------------------------------------------
ALTER TABLE audit_logs ADD COLUMN IF NOT EXISTS chain_sequence BIGINT;
ALTER TABLE audit_logs ADD COLUMN IF NOT EXISTS prev_hash VARCHAR(64);
ALTER TABLE audit_logs ADD COLUMN IF NOT EXISTS entry_hash VARCHAR(64);

CREATE UNIQUE INDEX IF NOT EXISTS uq_audit_logs_chain_sequence
    ON audit_logs (chain_sequence)
    WHERE chain_sequence IS NOT NULL;
CREATE INDEX IF NOT EXISTS ix_audit_logs_entry_hash
    ON audit_logs (entry_hash)
    WHERE entry_hash IS NOT NULL;

COMMENT ON COLUMN audit_logs.prev_hash IS 'Empreinte SHA-256 de l''entrée précédente (chaînage d''intégrité).';
COMMENT ON COLUMN audit_logs.entry_hash IS 'Empreinte SHA-256 canonique de cette entrée, incluant prev_hash.';
COMMENT ON COLUMN audit_logs.chain_sequence IS 'Ordre strict de chaînage, indépendant des identifiants techniques.';

-- Séquence dédiée au chaînage (append-only logique).
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_class WHERE relname = 'audit_logs_chain_seq') THEN
        CREATE SEQUENCE audit_logs_chain_seq OWNED BY NONE;
    END IF;
END $$;

-- Droits du rôle applicatif.
DO $$
BEGIN
    IF EXISTS (SELECT FROM pg_roles WHERE rolname = 'creditrisk_app') THEN
        EXECUTE 'GRANT SELECT, INSERT, UPDATE, DELETE ON auth_sessions TO creditrisk_app';
        EXECUTE 'GRANT USAGE, SELECT ON SEQUENCE audit_logs_chain_seq TO creditrisk_app';
    END IF;
END $$;

COMMIT;
