# CreditRisk AI — Revue de passage à l'échelle

**Date** : 28 octobre 2026
**Périmètre** : vérification réglementaire, questionnaire, critique des réponses simulées, architecture cible, cadrage IA, plan de correction, corrections P0 dans le code.

---

## Verdict en cinq phrases

1. Le socle technique est **meilleur** que ce que votre audit décrit : calculs déterministes, modèle de données déjà étendu aux personnes morales, privilèges PostgreSQL réellement minimaux.
2. Les sept défauts P0 sont **corrigés et prouvés par 15 tests** sur PostgreSQL — dont le plus grave, le plafond d'usure testé sur le mauvais taux.
3. Les faits réglementaires centraux **tiennent** (14 % banques / 24 % SFD sur le TEG, loi 2013-450, `Décision n°013/24/06/2016/CM/UMOA`), mais **trois références citées ne sont pas vérifiables** et ne doivent pas être présentées.
4. Ce qui reste n'est pas du code : c'est de la **gouvernance** (règles versionnées et approuvées, délégations chiffrées, suivi de remboursement fiable) et de la **reproductibilité** (aucun script de schéma, donc installation non reproductible).
5. Un modèle de scoring statistique est **impossible aujourd'hui** — pas difficile : impossible, faute d'historique. Continuer à afficher une « PD » issue d'un modèle de langage est le point qui disqualifierait l'outil devant un risque.

---

## Ce qui est corrigé (P0)

| Correctif | Effet | Tests |
|---|---|---|
| Verrouillage de connexion | 5 échecs → 15 min, journalisé, message non discriminant | 3 |
| Documentation d'API fermée | `/docs` absent par défaut, interdit en production | config |
| Contrôle d'accès par dossier | analyste = son portefeuille, agrégats scopés | 3 |
| Séparation des tâches | nul ne tranche son propre dossier, admin compris | 2 |
| Doublons clients | refus sur pièce d'identité / RCCM normalisés | 1 |
| **Usure sur le TAEG** | frais + assurance inclus, refus 422 et blocage 409 | 3 |
| En-têtes de sécurité | nosniff, DENY, no-store, HSTS, CORS explicite | manuel |
| Migration validée | SQL idempotent, rejoué en schéma jetable | 1 |

**15 tests, 0 échec, code de sortie 0.**

---

## Ce qui reste bloqué — et par qui

| Blocage | Qui doit agir | Pourquoi je ne peux pas le faire |
|---|---|---|
| ~~**Migration non appliquée** à `creditrisk_ai`~~ | — | **Résolu le 30 octobre 2026** : 0002a → 0001 → 0002 → 0003 appliquées par le propriétaire (`postgres`) via PgAdmin, sauvegarde préalable dans `backup_lot2_20261030`, doublon d'identité tranché et tracé. Voir `journal_lot2.md` §5. |
| **Réponses BFCI absentes** du dossier | vous | Aucun fichier BFCI dans le projet. Une critique sérieuse exige la source ; la grille est prête (mission 3). |
| **Historique de crédit** pour un modèle | la banque | Sans dossiers réels et résultats observés, aucun modèle n'est calibrable. |
| **Politique de crédit, délégations, définition du défaut** | la banque | Ce sont des décisions, pas des paramètres techniques. |
| **Références réglementaires non retrouvées** | vous / la banque | « Avis BCEAO n°007-12-2025 », « décret n°2015-79 », « circulaire n°003-2011/CB/C » : à obtenir avant citation. |

---

## Les trois erreurs de l'audit à corriger dans le document lui-même

1. **Le rôle « superviseur » n'existe pas.** Les rôles sont `admin`, `analyst`, `credit_committee`, `compliance_officer`, `auditor` — et chacun a un effet. Le vrai défaut était le contrôle par dossier.
2. **Les personnes morales sont partiellement couvertes** : les champs existent, l'analyse financière non. « Rien n'est fait » est faux, et se tromper dans ce sens fait perdre du temps.
3. **Les seuils décrits ne sont pas ceux du code** : le code applique DTI ≤ 0,33, PD ≤ 0,20, âge 18–70, incidents ≤ 3 — pas « 35 %, 65 000 + 30 000, 20 fois le revenu ». Ces valeurs sont peut-être votre cible ; elles ne sont pas votre présent.

---

## Les deux constats qui manquaient, et qui comptent plus que plusieurs autres

1. **Aucun script de création du schéma dans le dépôt.** Un examinateur ne peut pas reconstruire l'environnement. C'est un rejet en revue technique, avant même de parler de modèle.
2. **Le référentiel de seuils n'est pas versionné.** « Versionné en base » veut aujourd'hui dire « modifiable en base ». Sans version ni approbateur, la question « pourquoi ce refus ? » n'a pas de réponse fiable.

---

## Trajectoire recommandée

| Étape | Contenu | Durée |
|---|---|---|
| **1. Rendre l'outil utilisable** | appliquer la migration, retirer PD/LGD/pool affichés, bloquer le palier gratuit, retirer `admin` des décideurs | 1 semaine |
| **2. Rendre l'outil reproductible** | DDL complet + Alembic, CI, sauvegarde testée | 2 semaines |
| **3. Rendre l'outil défendable** | règles versionnées et approuvées, snapshots, délégations, audit append-only | 3–4 semaines |
| **4. Rendre l'outil complet** | TEG sur flux datés, personnes morales (états financiers, ratios, garanties) | 6–10 semaines |
| **5. Rendre l'outil prouvé** | pilote instrumenté pour produire des résultats observés → un jour, un modèle validé | pilote |

**Ne pas inverser 3 et 4.** Construire l'analyse financière des entreprises sur un moteur de règles non versionné ajoute de la surface à un défaut existant.

---

## Ce que je ne peux pas affirmer, et qu'il ne faut pas affirmer à ma place

- Qu'un modèle de scoring est validé : **aucun ne l'est, aucun n'est possible sans données**.
- Que la conformité ARTCI est acquise : la **base légale** et le **récépissé** relèvent de la banque (questions J2–J4).
- Que le dispositif prudentiel impose un scoring : **aucun texte UMOA identifié** ne l'impose ni ne l'interdit. La contrainte réelle est la maîtrise du risque et du contrôle interne.
- Que les valeurs BFCI reflètent une pratique : elles sont **[Fictif]**, par construction.

---

## Documents de ce dossier

| Fichier | Mission |
|---|---|
| `00_synthese.md` | ce document |
| `01_verification_faits.md` | mission 1 — vérification et correction des faits, avec références et niveaux de certitude |
| `02_questionnaire_v2.md` | mission 2 — questionnaire v2 (sections A à L), avec ce qui manquait et ce qui était mal priorisé |
| `03_critique_BFCI.md` | mission 3 — grille de critique et contrôles de cohérence (source absente, signalée) |
| `04_architecture_cible.md` | mission 4 — données, rôles, états, règles, TEG, analyse PM, audit, sécurité, exploitation |
| `05_cadrage_IA.md` | mission 5 — comparaison des quatre options, recommandation, retraits à opérer |
| `06_plan_correction.md` | mission 6 — plan P0 à P3 avec preuve, risque, critère d'acceptation, tests, effort, validation |

**Code modifié** : `app/main.py`, `app/config.py`, `app/auth/access.py` (nouveau), `app/services/login_protection.py` (nouveau), `app/services/pricing.py`, `app/services/decision_engine.py`, `app/routers/auth.py`, `app/routers/customers.py`, `app/routers/loans.py`, `app/routers/dashboard.py`, `app/models/security.py` (nouveau), `app/models/application.py`, `app/schemas/application.py`, `scripts/migrations/0001_p0_correctifs.sql` (nouveau), `tests/conftest.py`, `tests/test_p0.py`, `pytest.ini`.
