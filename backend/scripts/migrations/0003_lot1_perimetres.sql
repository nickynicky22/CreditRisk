-- ===========================================================================
-- 0003_lot1_perimetres.sql — LOT 1.A : cloisonnement par agence
--
-- Contenu :
--   * users.agency              : agence de rattachement d'un compte ;
--   * customers.agency          : agence propriétaire de la fiche client ;
--   * loan_applications.agency  : agence propriétaire du dossier, figée à la saisie.
--
-- Les valeurs existantes sont reprises de l'agence du créateur/saisisseur. Si ce
-- dernier n'a pas d'agence, la colonne reste NULL : un superviseur ne verra pas
-- ces dossiers (aucun droit ne découle d'un NULL).
--
-- Idempotent : rejouable sans erreur.
-- Exécution : psql -U <propriétaire> -d creditrisk_ai -f scripts/migrations/0003_lot1_perimetres.sql
-- ===========================================================================
BEGIN;

ALTER TABLE users
    ADD COLUMN IF NOT EXISTS agency VARCHAR(120);

ALTER TABLE customers
    ADD COLUMN IF NOT EXISTS agency VARCHAR(120);

ALTER TABLE loan_applications
    ADD COLUMN IF NOT EXISTS agency VARCHAR(120);

CREATE INDEX IF NOT EXISTS ix_users_agency ON users (agency);
CREATE INDEX IF NOT EXISTS ix_customers_agency ON customers (agency);
CREATE INDEX IF NOT EXISTS ix_loan_applications_agency ON loan_applications (agency);

UPDATE customers c
   SET agency = u.agency
  FROM users u
 WHERE c.created_by = u.id
   AND c.agency IS NULL
   AND u.agency IS NOT NULL;

UPDATE loan_applications a
   SET agency = u.agency
  FROM users u
 WHERE a.submitted_by = u.id
   AND a.agency IS NULL
   AND u.agency IS NOT NULL;

COMMENT ON COLUMN users.agency IS
    'Agence de rattachement : périmètre de lecture/décision des rôles superviseur et back-office.';
COMMENT ON COLUMN customers.agency IS
    'Agence propriétaire de la fiche client (figée à la création).';
COMMENT ON COLUMN loan_applications.agency IS
    'Agence propriétaire du dossier (figée à la saisie) : périmètre du superviseur.';

COMMIT;
