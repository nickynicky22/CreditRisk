-- =============================================================================
-- 0004_lot2_doublon_client.sql — suppression de la fiche client en double
--
-- Contexte : `CR-2026-000004` (Moussa Traoré, créée le 26/08/2026 15:52) est un
-- double de `CR-2026-000002` (même personne, pièce vérifiée, un dossier
-- approuvé). Après retrait de la pièce en double (0002a), la fiche subsistait
-- sans pièce d'identité mais avec six lignes de profil identiques à celles de
-- `CR-2026-000002`, à des espaces près.
--
-- Cette migration supprime cette fiche et ses six lignes filles, après les
-- avoir copiées dans `backup_lot2_20261101`. Le retour arrière
-- (`0004_lot2_doublon_client_rollback.sql`) les restaure à l'identique.
--
-- Garde-fous :
--   * la suppression n'a lieu que si la fiche n'a AUCUN dossier de crédit ;
--   * elle exige qu'une autre fiche porte la même pièce d'identité vérifiée ;
--   * tout est journalisé dans `audit_logs` (action DELETE) avant suppression ;
--   * rejouable : sans la fiche, le script ne fait rien.
--
-- Exécution : psql -U postgres -d creditrisk_ai -f .../0004_lot2_doublon_client.sql
-- =============================================================================
BEGIN;

CREATE SCHEMA IF NOT EXISTS backup_lot2_20261101;

CREATE TABLE IF NOT EXISTS backup_lot2_20261101.customers AS
SELECT * FROM customers WHERE customer_number = 'CR-2026-000004';

CREATE TABLE IF NOT EXISTS backup_lot2_20261101.customer_addresses AS
SELECT a.* FROM customer_addresses a
JOIN customers c ON c.id = a.customer_id
WHERE c.customer_number = 'CR-2026-000004';

CREATE TABLE IF NOT EXISTS backup_lot2_20261101.customer_employment AS
SELECT a.* FROM customer_employment a
JOIN customers c ON c.id = a.customer_id
WHERE c.customer_number = 'CR-2026-000004';

CREATE TABLE IF NOT EXISTS backup_lot2_20261101.customer_expenses AS
SELECT a.* FROM customer_expenses a
JOIN customers c ON c.id = a.customer_id
WHERE c.customer_number = 'CR-2026-000004';

CREATE TABLE IF NOT EXISTS backup_lot2_20261101.customer_household AS
SELECT a.* FROM customer_household a
JOIN customers c ON c.id = a.customer_id
WHERE c.customer_number = 'CR-2026-000004';

CREATE TABLE IF NOT EXISTS backup_lot2_20261101.customer_income AS
SELECT a.* FROM customer_income a
JOIN customers c ON c.id = a.customer_id
WHERE c.customer_number = 'CR-2026-000004';

CREATE TABLE IF NOT EXISTS backup_lot2_20261101.customer_liabilities AS
SELECT a.* FROM customer_liabilities a
JOIN customers c ON c.id = a.customer_id
WHERE c.customer_number = 'CR-2026-000004';

-- Preuve : la ligne complète de la fiche et le décompte de ses lignes filles.
INSERT INTO audit_logs (table_name, record_id, action, performed_by, old_values, new_values)
SELECT 'customers', c.id, 'DELETE', c.created_by, to_jsonb(c),
       jsonb_build_object(
           'reason', 'Fiche en double de CR-2026-000002 (même personne, profil identique, aucun dossier) : suppression après sauvegarde.',
           'customer_number', c.customer_number,
           'backup_schema', 'backup_lot2_20261101',
           'children', jsonb_build_object(
               'customer_addresses', (SELECT count(*) FROM customer_addresses x WHERE x.customer_id = c.id),
               'customer_employment', (SELECT count(*) FROM customer_employment x WHERE x.customer_id = c.id),
               'customer_expenses', (SELECT count(*) FROM customer_expenses x WHERE x.customer_id = c.id),
               'customer_household', (SELECT count(*) FROM customer_household x WHERE x.customer_id = c.id),
               'customer_income', (SELECT count(*) FROM customer_income x WHERE x.customer_id = c.id),
               'customer_liabilities', (SELECT count(*) FROM customer_liabilities x WHERE x.customer_id = c.id)
           ),
           'deleted_at', now()
       )
FROM customers c
WHERE c.customer_number = 'CR-2026-000004'
  AND NOT EXISTS (SELECT 1 FROM loan_applications la WHERE la.customer_id = c.id)
  -- La pièce en double a été retirée par 0002a : la condition porte donc sur la
  -- fiche conservée, dont l'identité est vérifiée.
  AND EXISTS (
      SELECT 1
      FROM customer_identification ci
      JOIN customers garde ON garde.id = ci.customer_id
      WHERE garde.customer_number = 'CR-2026-000002'
        AND ci.verified = true
  );

-- Suppression des lignes filles, puis de la fiche, sous les mêmes conditions.
DO $$
DECLARE
    fiche UUID;
BEGIN
    SELECT c.id INTO fiche
    FROM customers c
    WHERE c.customer_number = 'CR-2026-000004'
      AND NOT EXISTS (SELECT 1 FROM loan_applications la WHERE la.customer_id = c.id)
      AND EXISTS (
          SELECT 1
          FROM customer_identification ci
          JOIN customers garde ON garde.id = ci.customer_id
          WHERE garde.customer_number = 'CR-2026-000002'
            AND ci.verified = true
      );

    IF fiche IS NULL THEN
        RETURN;
    END IF;

    DELETE FROM customer_addresses         WHERE customer_id = fiche;
    DELETE FROM customer_employment        WHERE customer_id = fiche;
    DELETE FROM customer_expenses          WHERE customer_id = fiche;
    DELETE FROM customer_household         WHERE customer_id = fiche;
    DELETE FROM customer_income            WHERE customer_id = fiche;
    DELETE FROM customer_liabilities       WHERE customer_id = fiche;
    DELETE FROM customer_identification    WHERE customer_id = fiche;
    DELETE FROM customers                  WHERE id = fiche;
END $$;

COMMIT;
