# Journal consolidé — lots et blocs

Date : 27 novembre 2026.
Objet : index de tous les journaux du projet, avec le périmètre de chacun, les
preuves disponibles et les limites déclarées. Ce document ne remplace pas les
journaux détaillés : il indique où lire chaque preuve.

Dernière vérification globale : **317 tests backend, sortie 0, 196,34 s**
(`AI_MODE=disabled`, 6 décembre 2026) ; **build frontend sortie 0**, lint sortie 0
avec un avertissement préexistant (27 novembre 2026). Les trois écrans de
consultation du bloc F ont été parcourus dans Chromium le 6 décembre 2026
(détail dans `journal_bloc_F.md`, section 6).

---

## 1. Blocs de correction

| Bloc | Journal | Périmètre | Preuve principale |
|---|---|---|---|
| A | `journal_bloc_A.md` | Hygiène de l'archive, détection des secrets | Archive propre, `.gitleaks.toml` |
| B | `journal_bloc_B.md` | Capacité de remboursement par segment (LOT 2B) | 23 tests `test_lot2b_affordability.py` |
| C | `journal_bloc_C.md` | Trois écrans / correctifs du bloc C | Voir journal |
| D | `journal_bloc_D.md` | Convergence des migrations vers Alembic | `alembic current` = `0014_audit_action_vocabulary`, `alembic check` vert |
| E | `journal_bloc_E.md` | Notification client, alerte de délai, personnes liées, export, registre | 22 tests ciblés verts, suite complète 315 |
| F | `journal_bloc_F.md` | Interface : fiche client, comptes, rapports, dérogations | `npm run build` et `npm run lint` sortie 0 |
| G | `journal_bloc_G.md` | Documentation : journaux manquants, registre des risques, checklist, matrice, modèle de déclaration, références | Ce document et les fichiers listés |

Revue de code des blocs D et E : `revue_code_D_E.md`. Elle relève la correction de
`DELAI_DEPASSE` (plus réécrit à chaque consultation), le filtrage des fiches liées
dans les listes, la notification commitée avec le changement de statut et le
retrait de `trace_notification`.

## 2. Lots fonctionnels

| Lot | Journal | Périmètre | Preuve |
|---|---|---|---|
| 1 | `journal_lot1.md` | Démarrage, périmètres, sécurité | Voir journal |
| 1.A | `journal_lot1_controle_acces.md` | Cloisonnement des dossiers et des fiches | `app/auth/access.py`, tests de périmètre |
| 2 | `journal_lot2.md` | Identité, états, migrations, TEG | Voir journal ; TEG non modifié depuis |
| 2B | `journal_lot2b.md` | Capacité de remboursement par segment | **23 tests**, 27/11/2026 |
| 2C | `journal_lot2c.md` | Versions de règles, dérogations, délégations, refus | **8 tests** de règles pures + endpoints `lot2c_governance.py` |
| 2D | `journal_lot2d.md` | Connaissance client, garanties, consentement, rétention | **10 tests**, 27/11/2026 |
| 2E | `journal_bloc_E.md` | Compléments 2C/2D | **22 tests ciblés** |
| 3A | `journal_lot3a.md` | Personnes morales : modèle et saisie | **10 tests**, 27/11/2026 |
| 3B | `journal_lot3b.md` | Ratios et analyse financière | Voir journal |
| 3C | `journal_lot3c.md` | Parcours personnes morales et délégations | Voir journal |
| 4 | `journal_lot4.md` | Assistant IA, garde-fous | Voir journal ; PD/LGD retirées (P1-5) |
| 4B | `journal_lot4b.md` | Suivi, équité, données d'apprentissage | **21 tests**, 27/11/2026 |
| 5 | `journal_lot5.md` | Conteneurs, migrations, sauvegarde, CI, proxy, pagination, charge | Voir journal ; mesures locales |
| 5B | `journal_lot5b.md` | SSO, MFA, sessions, audit chaîné | **9 tests**, 27/11/2026 |
| 5C | `journal_lot5c.md` | Reporting, profils, exports, lecture seule | **4 tests**, 27/11/2026 |

## 3. Documents de référence

| Document | Contenu |
|---|---|
| `00_synthese.md` | Synthèse de la revue de passage à l'échelle |
| `01_verification_faits.md` | Faits réglementaires avec étiquettes de certitude |
| `02_questionnaire_v2.md` | Questionnaire à la banque, sections A à L |
| `03_critique_BFCI.md` | Grille de critique (source BFCI absente) |
| `04_architecture_cible.md` | Architecture cible |
| `05_cadrage_IA.md` | Options IA, limites PD/LGD |
| `06_plan_correction.md` | Plan P0 à P3 |
| `revue_commit_29707bf.md` | Revue du commit, code mort retiré, migrations 0013/0014 vérifiées |
| `correction_references_bceao.md` | Références citables et non citables |
| `registre_risques_residuels.md` | Risques ouverts, gravité, preuve, remédiation |
| `checklist_pilote.md` | Conditions à remplir avant un pilote réel |
| `matrice_roles_permissions.md` | Ce que le code applique, rôle par rôle |
| `modele_declaration_donnees.md` | Modèle de déclaration à compléter par la banque |
| `documentation/exploitation/` | Déploiement, sauvegarde, registre des traitements, rotation des secrets, immuabilité de l'audit |

## 4. Ce qui est prouvé, et ce qui ne l'est pas

**Prouvé par exécution :**

- 317 tests backend sur PostgreSQL, sortie 0, le 6 décembre 2026 (315 le
  27 novembre 2026) ;
- build et lint frontend sans erreur, le 27 novembre 2026 ;
- parcours navigateur des trois écrans du bloc F (fiche client, rapports,
  comptes), connexion auditeur et connexion admin avec MFA TOTP, le
  6 décembre 2026 ;
- chaîne Alembic convergée (`0014_audit_action_vocabulary`) et `alembic check`
  vert ;
- plafond d'usure sur le TAEG, contrôle d'accès par dossier et par agence,
  séparation des tâches, unicité des clients (tests P0) ;
- plafond de 10 points des dérogations et refus d'auto-approbation ;
- chaîne d'audit détectant une altération ;
- MFA des rôles privilégiés, expiration de session, révocation ;
- exports XLSX/PDF et journalisation des exports ;
- restauration de sauvegarde mesurée sur 50 000 dossiers (LOT 5).

**Non prouvé, déclaré comme tel :**

- aucun déploiement sur un serveur distant, aucune CI exécutée sur un runner ;
- aucun parcours navigateur du panneau de dérogations (aucun dossier de prêt
  ouvert), de la pagination au-delà d'une page, ni de l'affichage mobile ; le
  dépôt d'une pièce et la création d'un compte ont été vérifiés le
  6 décembre 2026 ;
- aucun annuaire SSO réel, aucun envoi réel de notification client ;
- aucun modèle statistique calibré : pas de PD, LGD ni perte attendue affichées ;
- durées de conservation, seuils, plafonds de délégation et codes de refus non
  validés par la banque ;
- journal d'audit chaîné mais non append-only ;
- `gitleaks` non rejoué lors des derniers blocs.

## 5. État du dépôt

Les blocs D, E, F et G, ainsi que les corrections du 6 décembre 2026, ont été
commités ensemble le 6 décembre 2026 ; le commit antérieur est `3b65ccb`
(« feat(migrations): aligner les modèles et supprimer le DDL au démarrage »).
Rien n'a été poussé vers un dépôt distant.
