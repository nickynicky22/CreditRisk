-- =============================================================================
-- 0005_lot1_agences_donnees_existantes_rollback.sql
--
-- Remet à NULL l'agence des seules lignes inscrites dans
-- `backup_lot2_20261101.agences_reprises`, et uniquement si leur agence vaut
-- encore la valeur posée par 0005. Une agence modifiée depuis n'est pas
-- touchée. Le journal est conservé.
--
-- Exécution par le PROPRIÉTAIRE uniquement : retirer une agence à un dossier
-- clos est interdit par `trg_application_status_guard` en fonctionnement
-- normal. Le déclencheur est donc neutralisé le temps du retour arrière, puis
-- immédiatement réactivé (le DDL échoue si le script est lancé par un autre
-- rôle, ce qui est le comportement voulu).
-- =============================================================================
BEGIN;

ALTER TABLE loan_applications DISABLE TRIGGER trg_application_status_guard;

DO $$
DECLARE
    ligne RECORD;
BEGIN
    IF to_regclass('backup_lot2_20261101.agences_reprises') IS NULL THEN
        RAISE NOTICE 'Aucune reprise enregistrée : rien à annuler.';
        RETURN;
    END IF;

    FOR ligne IN SELECT * FROM backup_lot2_20261101.agences_reprises
    LOOP
        IF ligne.table_name = 'users' THEN
            UPDATE users SET agency = ligne.old_agency
            WHERE id = ligne.record_id AND agency = ligne.new_agency;
        ELSIF ligne.table_name = 'customers' THEN
            UPDATE customers SET agency = ligne.old_agency
            WHERE id = ligne.record_id AND agency = ligne.new_agency;
        ELSIF ligne.table_name = 'loan_applications' THEN
            UPDATE loan_applications SET agency = ligne.old_agency
            WHERE id = ligne.record_id AND agency = ligne.new_agency;
        END IF;
    END LOOP;
END $$;

ALTER TABLE loan_applications ENABLE TRIGGER trg_application_status_guard;

COMMIT;
