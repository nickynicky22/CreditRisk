-- =============================================================================
-- 0002a_lot2_doublon_identite.sql — résolution du doublon d'identité avant 0002
--
-- Contexte : la pièce « CNI · CI-MT-2015-011234 » existait sur deux fiches :
--   * CR-2026-000002 — pièce vérifiée, un dossier approuvé ;
--   * CR-2026-000004 — même personne, pièce NON vérifiée, aucun dossier.
-- La migration 0002 refuse volontairement de s'appliquer dans cet état : la
-- fusion de deux fiches client est une décision métier, pas une opération SQL.
--
-- Ce script ne supprime AUCUNE fiche client. Il :
--   1. sauvegarde les tables concernées dans le schéma backup_lot2_20261030 ;
--   2. conserve la ligne d'identification en conflit dans audit_logs (action
--      DELETE, seule valeur autorisée par audit_logs_action_check) avec la
--      raison, le numéro de client et l'horodatage ;
--   3. retire uniquement la pièce non vérifiée qui n'a aucun dossier ;
--   4. interrompt la transaction si un doublon subsiste.
--
-- La fiche CR-2026-000004 subsiste, sans pièce : sa suppression ou sa fusion
-- avec CR-2026-000002 reste une décision de la banque (statuts autorisés :
-- nouveau, existant — il n'existe pas de statut « archivé »).
--
-- Exécuté par le propriétaire de la base (postgres) le 2026-10-30, avant
-- 0001 → 0002 → 0003. Rejouable : sans doublon, il ne fait rien.
-- =============================================================================
BEGIN;

CREATE SCHEMA IF NOT EXISTS backup_lot2_20261030;
CREATE TABLE IF NOT EXISTS backup_lot2_20261030.users AS TABLE public.users;
CREATE TABLE IF NOT EXISTS backup_lot2_20261030.customers AS TABLE public.customers;
CREATE TABLE IF NOT EXISTS backup_lot2_20261030.customer_identification AS TABLE public.customer_identification;
CREATE TABLE IF NOT EXISTS backup_lot2_20261030.loan_applications AS TABLE public.loan_applications;
CREATE TABLE IF NOT EXISTS backup_lot2_20261030.audit_logs AS TABLE public.audit_logs;

INSERT INTO audit_logs (table_name, record_id, action, performed_by, old_values, new_values)
SELECT 'customer_identification', ci.id, 'DELETE', c.created_by,
       to_jsonb(ci),
       jsonb_build_object(
           'reason', 'Doublon CNI-CI-MT-2015-011234 : fiche CR-2026-000004 sans dossier, pièce non vérifiée ; fiche conservée CR-2026-000002 avec dossier approuvé et pièce vérifiée.',
           'customer_number', c.customer_number,
           'archived_at', now()
       )
FROM customer_identification ci
JOIN customers c ON c.id = ci.customer_id
WHERE upper(regexp_replace(ci.document_number, '[^A-Za-z0-9]', '', 'g')) = 'CNICIMT2015011234'
  AND ci.verified = false
  AND NOT EXISTS (SELECT 1 FROM loan_applications la WHERE la.customer_id = ci.customer_id);

DELETE FROM customer_identification ci
WHERE upper(regexp_replace(ci.document_number, '[^A-Za-z0-9]', '', 'g')) = 'CNICIMT2015011234'
  AND ci.verified = false
  AND NOT EXISTS (SELECT 1 FROM loan_applications la WHERE la.customer_id = ci.customer_id);

DO $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM customer_identification
        GROUP BY document_type, upper(regexp_replace(document_number, '[^A-Za-z0-9]', '', 'g'))
        HAVING count(*) > 1
    ) THEN
        RAISE EXCEPTION 'Doublon d''identité encore présent après archivage : migration interrompue.';
    END IF;
END $$;

COMMIT;
