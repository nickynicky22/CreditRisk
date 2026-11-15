-- ============================================================
-- CreditRisk AI — Création du rôle applicatif
-- À exécuter dans pgAdmin (Query Tool, base creditrisk_ai) APRÈS schema.sql
-- Bonne pratique bancaire : l'API ne se connecte jamais avec le compte
-- superuser "postgres". Elle utilise un rôle dédié aux droits limités.
-- ============================================================

-- Remplace 'CHANGE_MOI' par un vrai mot de passe, et utilise CE MÊME mot de passe
-- dans le fichier .env du backend (DATABASE_URL).
-- Ce bloc est rejouable sans erreur : il crée le rôle s'il n'existe pas,
-- ou met simplement à jour son mot de passe s'il existe déjà.
DO $$
BEGIN
    IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = 'creditrisk_app') THEN
        CREATE ROLE creditrisk_app WITH LOGIN PASSWORD 'creditrisk_ai';
    ELSE
        ALTER ROLE creditrisk_app WITH LOGIN PASSWORD 'creditrisk_ai';
    END IF;
END
$$;

GRANT ALL PRIVILEGES ON DATABASE creditrisk_ai TO creditrisk_app;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO creditrisk_app;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO creditrisk_app;

-- Les migrations créent des tables après ce script (login_attempts,
-- application_status_transitions). Les droits par défaut évitent qu'elles
-- restent inaccessibles au rôle applicatif.
ALTER DEFAULT PRIVILEGES FOR ROLE postgres IN SCHEMA public
    GRANT SELECT, INSERT, UPDATE, DELETE ON TABLES TO creditrisk_app;
ALTER DEFAULT PRIVILEGES FOR ROLE postgres IN SCHEMA public
    GRANT USAGE, SELECT ON SEQUENCES TO creditrisk_app;

-- Rattrapage pour une base où les migrations ont déjà créé ces objets.
DO $$
BEGIN
    IF to_regclass('public.login_attempts') IS NOT NULL THEN
        EXECUTE 'GRANT SELECT, INSERT, UPDATE, DELETE ON login_attempts TO creditrisk_app';
        EXECUTE 'GRANT USAGE, SELECT ON SEQUENCE login_attempts_id_seq TO creditrisk_app';
    END IF;
    IF to_regclass('public.application_status_transitions') IS NOT NULL THEN
        EXECUTE 'GRANT SELECT, INSERT, UPDATE, DELETE ON application_status_transitions TO creditrisk_app';
        EXECUTE 'GRANT USAGE, SELECT ON SEQUENCE application_status_transitions_id_seq TO creditrisk_app';
    END IF;
END $$;

-- Vérification
SELECT rolname, rolcanlogin FROM pg_roles WHERE rolname = 'creditrisk_app';
