-- =============================================================================
-- 0007_lot3c_parcours_personnes_morales_rollback.sql — descente du LOT 3C
--
-- Retire les validations puis la table des délégations. Aucune donnée des
-- personnes physiques n'est touchée.
-- =============================================================================
BEGIN;

DROP TABLE IF EXISTS application_validations;
DROP TABLE IF EXISTS delegation_rules;

COMMIT;
