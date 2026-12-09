-- Données de référence minimales — LOT 5
-- Tables de référence uniquement (aucune donnée client), générées depuis
-- la base de développement. Utilisées par la CI et par une installation neuve.
-- Idempotent : ON CONFLICT DO NOTHING.

BEGIN;

-- decision_rules : 6 ligne(s)
INSERT INTO "decision_rules" ("id", "rule_code", "rule_label", "rule_category", "segment", "threshold_value", "comparison_operator", "is_blocking", "is_active", "created_at") VALUES (1, 'AGE_MIN', 'Âge minimum emprunteur', 'age', NULL, 18.0000, '>=', TRUE, TRUE, '2026-08-19T16:47:02.490959+02:00') ON CONFLICT DO NOTHING;
INSERT INTO "decision_rules" ("id", "rule_code", "rule_label", "rule_category", "segment", "threshold_value", "comparison_operator", "is_blocking", "is_active", "created_at") VALUES (2, 'AGE_MAX', 'Âge maximum emprunteur', 'age', NULL, 70.0000, '<=', TRUE, TRUE, '2026-08-19T16:47:02.490959+02:00') ON CONFLICT DO NOTHING;
INSERT INTO "decision_rules" ("id", "rule_code", "rule_label", "rule_category", "segment", "threshold_value", "comparison_operator", "is_blocking", "is_active", "created_at") VALUES (3, 'DTI_MAX', 'Taux d''endettement maximum (DTI)', 'dti', NULL, 0.3300, '<=', TRUE, TRUE, '2026-08-19T16:47:02.490959+02:00') ON CONFLICT DO NOTHING;
INSERT INTO "decision_rules" ("id", "rule_code", "rule_label", "rule_category", "segment", "threshold_value", "comparison_operator", "is_blocking", "is_active", "created_at") VALUES (5, 'INCIDENTS_MAX', 'Nombre maximum d''incidents non résolus', 'incidents', NULL, 3.0000, '<=', FALSE, TRUE, '2026-08-19T16:47:02.490959+02:00') ON CONFLICT DO NOTHING;
INSERT INTO "decision_rules" ("id", "rule_code", "rule_label", "rule_category", "segment", "threshold_value", "comparison_operator", "is_blocking", "is_active", "created_at") VALUES (6, 'TAEG_USURY', 'TAEG proposé <= taux d''usure BCEAO en vigueur', 'taeg', NULL, 0.0000, '<=', TRUE, TRUE, '2026-08-19T16:47:02.490959+02:00') ON CONFLICT DO NOTHING;
INSERT INTO "decision_rules" ("id", "rule_code", "rule_label", "rule_category", "segment", "threshold_value", "comparison_operator", "is_blocking", "is_active", "created_at") VALUES (4, 'PD_MAX', 'Probabilité de défaut maximale acceptable', 'pd', NULL, 0.2000, '<=', TRUE, FALSE, '2026-08-19T16:47:02.490959+02:00') ON CONFLICT DO NOTHING;

-- regulatory_usury_rates : 2 ligne(s)
INSERT INTO "regulatory_usury_rates" ("id", "institution_category", "max_taeg_percent", "effective_from", "effective_to", "decision_reference", "created_at") VALUES (1, 'banque', 14.00, '2026-06-01', NULL, 'Décision n°19/29-12-2025/CM/UMOA', '2026-08-19T16:47:02.490959+02:00') ON CONFLICT DO NOTHING;
INSERT INTO "regulatory_usury_rates" ("id", "institution_category", "max_taeg_percent", "effective_from", "effective_to", "decision_reference", "created_at") VALUES (2, 'etablissement_financier_sfd', 24.00, '2026-06-01', NULL, 'Décision n°19/29-12-2025/CM/UMOA', '2026-08-19T16:47:02.490959+02:00') ON CONFLICT DO NOTHING;

-- loan_types : 10 ligne(s)
INSERT INTO "loan_types" ("id", "code", "label_fr", "segment", "min_rate_percent", "max_rate_percent", "max_duration_months") VALUES (1, 'CONSO', 'Crédit à la consommation', 'particulier', 6.00, 12.00, 60) ON CONFLICT DO NOTHING;
INSERT INTO "loan_types" ("id", "code", "label_fr", "segment", "min_rate_percent", "max_rate_percent", "max_duration_months") VALUES (2, 'AUTO', 'Crédit automobile', 'particulier', 5.50, 10.00, 72) ON CONFLICT DO NOTHING;
INSERT INTO "loan_types" ("id", "code", "label_fr", "segment", "min_rate_percent", "max_rate_percent", "max_duration_months") VALUES (3, 'IMMO', 'Crédit immobilier', 'particulier', 5.00, 9.00, 240) ON CONFLICT DO NOTHING;
INSERT INTO "loan_types" ("id", "code", "label_fr", "segment", "min_rate_percent", "max_rate_percent", "max_duration_months") VALUES (4, 'ETUDES', 'Crédit étudiant', 'particulier', 4.00, 8.00, 84) ON CONFLICT DO NOTHING;
INSERT INTO "loan_types" ("id", "code", "label_fr", "segment", "min_rate_percent", "max_rate_percent", "max_duration_months") VALUES (5, 'SANTE', 'Crédit santé', 'particulier', 5.00, 9.00, 36) ON CONFLICT DO NOTHING;
INSERT INTO "loan_types" ("id", "code", "label_fr", "segment", "min_rate_percent", "max_rate_percent", "max_duration_months") VALUES (6, 'DECOUVERT', 'Découvert autorisé', 'particulier', 8.00, 14.00, 12) ON CONFLICT DO NOTHING;
INSERT INTO "loan_types" ("id", "code", "label_fr", "segment", "min_rate_percent", "max_rate_percent", "max_duration_months") VALUES (7, 'RENOUV', 'Crédit renouvelable', 'particulier', 9.00, 15.00, 36) ON CONFLICT DO NOTHING;
INSERT INTO "loan_types" ("id", "code", "label_fr", "segment", "min_rate_percent", "max_rate_percent", "max_duration_months") VALUES (8, 'EQUIP_PME', 'Crédit équipement PME', 'pme', 6.00, 11.00, 60) ON CONFLICT DO NOTHING;
INSERT INTO "loan_types" ("id", "code", "label_fr", "segment", "min_rate_percent", "max_rate_percent", "max_duration_months") VALUES (9, 'TRESO_PME', 'Crédit trésorerie / fonds de roulement', 'pme', 7.00, 13.00, 24) ON CONFLICT DO NOTHING;
INSERT INTO "loan_types" ("id", "code", "label_fr", "segment", "min_rate_percent", "max_rate_percent", "max_duration_months") VALUES (10, 'INVEST_ENT', 'Crédit investissement entreprise', 'entreprise', 5.50, 10.00, 120) ON CONFLICT DO NOTHING;

-- credit_rating_scale : 10 ligne(s)
INSERT INTO "credit_rating_scale" ("id", "grade", "min_pd", "max_pd", "label", "display_order") VALUES (1, 'AAA', 0.0000, 0.0050, 'Risque exceptionnel', 1) ON CONFLICT DO NOTHING;
INSERT INTO "credit_rating_scale" ("id", "grade", "min_pd", "max_pd", "label", "display_order") VALUES (2, 'AA', 0.0050, 0.0100, 'Risque très faible', 2) ON CONFLICT DO NOTHING;
INSERT INTO "credit_rating_scale" ("id", "grade", "min_pd", "max_pd", "label", "display_order") VALUES (3, 'A', 0.0100, 0.0200, 'Risque faible', 3) ON CONFLICT DO NOTHING;
INSERT INTO "credit_rating_scale" ("id", "grade", "min_pd", "max_pd", "label", "display_order") VALUES (4, 'BBB', 0.0200, 0.0400, 'Risque modéré', 4) ON CONFLICT DO NOTHING;
INSERT INTO "credit_rating_scale" ("id", "grade", "min_pd", "max_pd", "label", "display_order") VALUES (5, 'BB', 0.0400, 0.0700, 'Risque modéré-élevé', 5) ON CONFLICT DO NOTHING;
INSERT INTO "credit_rating_scale" ("id", "grade", "min_pd", "max_pd", "label", "display_order") VALUES (6, 'B', 0.0700, 0.1200, 'Risque élevé', 6) ON CONFLICT DO NOTHING;
INSERT INTO "credit_rating_scale" ("id", "grade", "min_pd", "max_pd", "label", "display_order") VALUES (7, 'CCC', 0.1200, 0.2000, 'Risque très élevé', 7) ON CONFLICT DO NOTHING;
INSERT INTO "credit_rating_scale" ("id", "grade", "min_pd", "max_pd", "label", "display_order") VALUES (8, 'CC', 0.2000, 0.3500, 'Risque critique', 8) ON CONFLICT DO NOTHING;
INSERT INTO "credit_rating_scale" ("id", "grade", "min_pd", "max_pd", "label", "display_order") VALUES (9, 'C', 0.3500, 0.6000, 'Risque sévère', 9) ON CONFLICT DO NOTHING;
INSERT INTO "credit_rating_scale" ("id", "grade", "min_pd", "max_pd", "label", "display_order") VALUES (10, 'D', 0.6000, 1.0000, 'Défaut probable', 10) ON CONFLICT DO NOTHING;

-- Les identifiants ci-dessus sont explicites : sans recalage, la prochaine
-- insertion automatique (synchronisation du référentiel, tests) réutilise un
-- identifiant déjà pris et viole la clé primaire.
SELECT setval(pg_get_serial_sequence('decision_rules', 'id'),
              COALESCE((SELECT MAX(id) FROM decision_rules), 0) + 1, false);
SELECT setval(pg_get_serial_sequence('regulatory_usury_rates', 'id'),
              COALESCE((SELECT MAX(id) FROM regulatory_usury_rates), 0) + 1, false);
SELECT setval(pg_get_serial_sequence('loan_types', 'id'),
              COALESCE((SELECT MAX(id) FROM loan_types), 0) + 1, false);
SELECT setval(pg_get_serial_sequence('credit_rating_scale', 'id'),
              COALESCE((SELECT MAX(id) FROM credit_rating_scale), 0) + 1, false);

COMMIT;
