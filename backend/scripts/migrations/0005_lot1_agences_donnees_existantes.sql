-- =============================================================================
-- 0005_lot1_agences_donnees_existantes.sql — rattachement des données héritées
--
-- Les dossiers, clients et comptes créés avant le cloisonnement ont
-- `agency = NULL` : aucun superviseur ne les voit (règle voulue : aucun droit
-- ne découle d'un NULL). Ce script leur attribue une agence provisoire.
--
-- VALEUR PROVISOIRE : « Agence d'Abidjan ». La banque doit la remplacer par
-- l'agence réelle de chaque dossier ; c'est une donnée d'exploitation, pas une
-- valeur technique. Modifier la constante ci-dessous avant exécution si besoin.
--
-- Prérequis : le déclencheur `trg_application_status_guard` doit être celui de
-- 0002 (version du 1er novembre 2026), qui autorise le rattachement INITIAL
-- d'une agence sur un dossier clos. Sur une base migrée avant cette date,
-- rejouer 0002 avec le propriétaire avant ce script.
--
-- Traçabilité : les lignes reprises sont inscrites dans
-- `backup_lot2_20261101.agences_reprises` avant modification ;
-- `0005_lot1_agences_donnees_existantes_rollback.sql` les remet à NULL.
--
-- Exécution : propriétaire de la base (les dossiers clos sont protégés par le
-- déclencheur, que seul le propriétaire peut redéployer).
-- =============================================================================
BEGIN;

CREATE SCHEMA IF NOT EXISTS backup_lot2_20261101;

CREATE TABLE IF NOT EXISTS backup_lot2_20261101.agences_reprises (
    table_name  TEXT NOT NULL,
    record_id   UUID NOT NULL,
    old_agency  TEXT,
    new_agency  TEXT NOT NULL,
    PRIMARY KEY (table_name, record_id)
);

-- 1. Comptes
INSERT INTO backup_lot2_20261101.agences_reprises (table_name, record_id, old_agency, new_agency)
SELECT 'users', u.id, u.agency, 'Agence d''Abidjan'
FROM users u
WHERE u.agency IS NULL
ON CONFLICT (table_name, record_id) DO NOTHING;

UPDATE users SET agency = 'Agence d''Abidjan' WHERE agency IS NULL;

-- 2. Fiches clients
INSERT INTO backup_lot2_20261101.agences_reprises (table_name, record_id, old_agency, new_agency)
SELECT 'customers', c.id, c.agency, 'Agence d''Abidjan'
FROM customers c
WHERE c.agency IS NULL
ON CONFLICT (table_name, record_id) DO NOTHING;

UPDATE customers SET agency = 'Agence d''Abidjan' WHERE agency IS NULL;

-- 3. Dossiers (y compris clos : rattachement initial NULL -> valeur uniquement)
INSERT INTO backup_lot2_20261101.agences_reprises (table_name, record_id, old_agency, new_agency)
SELECT 'loan_applications', a.id, a.agency, 'Agence d''Abidjan'
FROM loan_applications a
WHERE a.agency IS NULL
ON CONFLICT (table_name, record_id) DO NOTHING;

UPDATE loan_applications SET agency = 'Agence d''Abidjan' WHERE agency IS NULL;

COMMIT;
