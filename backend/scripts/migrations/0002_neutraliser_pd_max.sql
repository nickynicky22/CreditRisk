-- =============================================================================
-- 0002_neutraliser_pd_max.sql — Neutralisation de la règle PD_MAX
--
-- Pourquoi : la valeur comparée au seuil PD_MAX n'est pas une probabilité de
-- défaut calibrée sur des résultats observés, mais une sortie de règles. La
-- confronter à un seuil présenté comme prudentiel est circulaire et donne une
-- fausse apparence de mesure quantitative (documentation/audit_2026/05_cadrage_IA.md).
--
-- Double filet :
--   1. cette migration désactive la règle dans le référentiel (trace visible) ;
--   2. app/services/policy.py ignore PD_MAX tant que pd_is_calibrated vaut False,
--      y compris si la règle était réactivée par erreur.
--
-- Réactivation : uniquement après validation indépendante d'un modèle calibré.
-- Idempotent : rejouable sans erreur.
-- =============================================================================
BEGIN;

UPDATE decision_rules
   SET is_active = FALSE
 WHERE rule_code = 'PD_MAX'
   AND is_active = TRUE;

-- Pas de COMMENT ON TABLE ici : la modification d'un commentaire exige d'être
-- propriétaire de la table, alors que le compte applicatif doit pouvoir rejouer
-- cette migration. L'intention est documentée dans l'en-tête ci-dessus.

COMMIT;
