# Registre des risques résiduels

Date : 27 novembre 2026.
Objet : ce qui reste ouvert après les blocs D, E, F et les lots 2 à 5, avec le
niveau de preuve disponible. Aucun de ces risques n'est « accepté » : ils sont
**ouverts** et attendent une décision de la banque ou un lot ultérieur.

Échelle de gravité : **Élevé** (empêche un pilote ou une décision défendable),
**Moyen** (dégrade la preuve ou l'exploitation), **Faible** (dette sans effet
immédiat).

---

## 1. Risques de modèle et de décision

| # | Risque | Gravité | État / preuve | Ce qu'il faudrait |
|---|---|---|---|---|
| R1 | Aucun modèle statistique calibré : pas de PD, LGD ni perte attendue observées | Élevé | PD/LGD/perte attendue retirées de l'API et des écrans (P1-5) ; règle `PD_MAX` neutralisée. Aucun générateur de PDF ne subsiste dans le code. | Un historique de dossiers et de résultats observés, puis une validation de modèle par le risque. |
| R2 | Le score affiché reste un avis d'assistant, pas une mesure | Moyen | Le score est un indicateur ; `analysis_reliable = false` quand les données manquent. Aucune mention de « probabilité » dans l'interface. | Retirer ou requalifier explicitement tout score dans les documents remis au client. |
| R3 | Les seuils du référentiel (0,40 / 0,33 / 0,45, 70 000 FCFA, 30 000 par personne à charge) ne sont pas approuvés par la banque | Élevé | Lus dans `business_rules_pm_2026_1.json`, jamais codés en dur (test dédié). | Approbation formelle d'une version initiale par le comité de crédit (LOT 2C). |
| R4 | Durées de conservation (10 ans / 5 ans / 3 ans) non vérifiées juridiquement | Moyen | Codées dans `calculate_retention_period` ; `01_verification_faits.md` les classe **[À confirmer]**. | Politique de conservation de la banque, puis paramétrage. |
| R5 | Aucune analyse financière des personnes morales (ratios, DSCR, BFR, notation) | Élevé | Le LOT 3A livre la donnée (13 agrégats, 3 exercices) ; le LOT 3B couvre les ratios, pas la notation. | Chantier P2-8, après validation du moteur de règles versionné. |
| R6 | Le TEG ne traite pas les différés ni les échéances irrégulières | Moyen | Formule à mensualités constantes ; cas de référence vérifié (DTI 0,3461, TAEG testé). | Calcul sur flux datés (XIRR) et 20 cas de validation (P1-9). |

## 2. Risques de conformité et de données personnelles

| # | Risque | Gravité | État / preuve | Ce qu'il faudrait |
|---|---|---|---|---|
| R7 | Tout appel à un modèle externe est un transfert hors de Côte d'Ivoire soumis à autorisation (loi n°2013-450, art. 26) | Élevé | `AI_ENABLED=false` par défaut ; palier gratuit interdit en production ; registre des traitements mentionne le transfert possible en mode `gemini`. | Décision de conformité et, si l'IA est activée, autorisation ARTCI. |
| R8 | Aucun récépissé ou autorisation ARTCI n'est joint au dossier | Élevé | Registre des traitements généré (`registre_traitements.md`), durées et destinataires étiquetés « hypothèse ». | La banque, déjà déclarante, produit ses récépissés. |
| R9 | Envoi de la notification client non prouvé | Moyen | `CLIENT_NOTIFICATION` journalisé dans la même transaction que le changement de statut ; mention « sous 48 heures ». Aucun canal SMS/email branché. | Brancher un canal et conserver la preuve de réception. |
| R10 | Export d'un dossier (DSAR) réservé à la conformité et à l'audit, mais procédure de remise non définie | Moyen | `GET /customers/{id}/export`, journalisé `EXPORT_DOSSIER`, sans chemin de stockage. | Procédure signée de remise et de vérification d'identité du demandeur. |
| R11 | Consentement saisi mais non recueilli par un canal probant | Moyen | Champs `consent_obtained`, `consent_date`, `consent_reference` sur la demande. | Formulaire client et preuve de recueil. |

## 3. Risques de sécurité et d'exploitation

| # | Risque | Gravité | État / preuve | Ce qu'il faudrait |
|---|---|---|---|---|
| R12 | Le journal d'audit est chaîné mais **modifiable** | Élevé | `verify_audit_chain` détecte une altération (test 5B) ; déclencheurs et révocation de droits **non appliqués** (`audit_immutabilite.md`, proposition). | Migration de déclencheurs + `REVOKE UPDATE, DELETE` + ancrage externe. |
| R13 | SSO livré en mode démonstration, aucun annuaire réel | Élevé | `/auth/sso/demo/callback`, mapping groupe → rôle testé ; MFA TOTP testée. | Connecteur OIDC de la banque et test avec un compte réel. |
| R14 | Aucun déploiement sur un serveur distant ; une seule instance | Moyen | Images, migrations, sauvegarde/restauration, proxy vérifiés localement (`journal_lot5.md`). | Recette sur l'infrastructure cible. |
| R15 | `gitleaks` non rejoué récemment | Faible | Binaire absent, démon Docker arrêté lors des derniers blocs. La CI contient la tâche. | Rejouer le scan avant tout dépôt distant. |
| R16 | Sauvegarde non chiffrée par le script, pas d'archivage WAL | Moyen | `scripts/backup.sh` (dump + SHA-256), `scripts/restore.sh` testés (50 000 clients). | Chiffrement au stockage de destination, RPO/RTO validés. |
| R17 | Aucun test d'intrusion ni audit d'accessibilité | Moyen | En-têtes de sécurité, CORS, sessions, MFA testés unitairement. | Test d'intrusion avant production. |

## 4. Risques de dette et de cohérence documentaire

| # | Risque | Gravité | État / preuve | Ce qu'il faudrait |
|---|---|---|---|---|
| R18 | Le vocabulaire des rôles est mixte (anglais accepté à la création de compte, libellés français dans les dérogations) | Faible | `schemas/user.py` n'accepte que 11 rôles anglais ; `derogations.py` contient aussi `analyste`, `charge_clientelle`. | Harmoniser sur la nomenclature de la banque. |
| R19 | Le bloc F n'a pas été parcouru dans un navigateur | Faible | `npm run build` et `npm run lint` passent ; aucun test visuel. | Recette fonctionnelle des trois écrans (fiche client, rapports, comptes). |
| R20 | Plusieurs tests sont faibles et le disent | Moyen | `test_lot4b_features.py` accepte `True` ou `False` sur la date de bascule ; le LOT 5C ne teste que le type MIME des exports. | Renforcer ces assertions quand les règles seront fixées. |
| R21 | Aucune CI exécutée sur un runner distant | Moyen | Workflow écrit et commandes rejouées localement ; rien n'a été poussé. | Premier passage sur GitHub, puis rendre le pipeline bloquant. |

---

## Synthèse

- **Bloquants pour un pilote réel** : R1, R3, R7/R8, R12, R13.
- **Bloquants pour une mise en production** : les précédents, plus R5, R14, R16, R17, R21.
- **Ce qui est prouvé aujourd'hui** : contrôle d'accès par dossier et par agence,
  séparation des tâches, plafond d'usure sur le TAEG, unicité des clients, MFA des
  rôles privilégiés, chaîne d'audit détectant une altération, exports journalisés,
  build frontend.

Aucune ligne de ce registre ne constitue une acceptation de risque : l'acceptation
appartient au comité des risques de la banque.
