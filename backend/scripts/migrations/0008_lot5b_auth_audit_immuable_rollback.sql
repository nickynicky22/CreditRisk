-- Rollback 0008_lot5b_auth_audit_immuable.sql
BEGIN;
DROP SEQUENCE IF EXISTS audit_logs_chain_seq;
DROP INDEX IF EXISTS uq_audit_logs_chain_sequence;
DROP INDEX IF EXISTS ix_audit_logs_entry_hash;
ALTER TABLE audit_logs DROP COLUMN IF EXISTS chain_sequence;
ALTER TABLE audit_logs DROP COLUMN IF EXISTS prev_hash;
ALTER TABLE audit_logs DROP COLUMN IF EXISTS entry_hash;
DROP TABLE IF EXISTS auth_sessions;
DROP INDEX IF EXISTS uq_users_sso_identity;
ALTER TABLE users DROP COLUMN IF EXISTS totp_secret;
ALTER TABLE users DROP COLUMN IF EXISTS mfa_enabled;
ALTER TABLE users DROP COLUMN IF EXISTS mfa_confirmed_at;
ALTER TABLE users DROP COLUMN IF EXISTS sso_provider;
ALTER TABLE users DROP COLUMN IF EXISTS sso_subject;
ALTER TABLE users DROP COLUMN IF EXISTS password_changed_at;
COMMIT;
