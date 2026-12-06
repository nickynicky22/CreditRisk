# Lot 6 — Dossier documentaire et recette

## 1. Périmètre réellement livré

L'application est un backend FastAPI/PostgreSQL. Elle ne repose ni sur
Cloudflare Workers, ni sur Freebuff, ni sur une base D1. Le frontend consomme
l'API exposée par le backend.

| Élément | Valeur vérifiée |
|---|---|
| Tests backend | 317 |
| Tables PostgreSQL | 76 |
| Révisions Alembic | 14 (dernière : `0014_audit_action_vocabulary`) |
| Schéma de test | `creditrisk_test`, isolé de `public` |
| Santé | `GET /health`, `GET /health/ready` |

Mise à jour du 6 décembre 2026 : la suite complète compte **317 tests réussis**
(sortie 0, 196,34 s, `AI_MODE=disabled`) et la chaîne Alembic va jusqu'à
`0014_audit_action_vocabulary`. Deux migrations ont été ajoutées après une
vérification navigateur : `0013_audit_chain_sequence` (séquence de chaînage de
l'audit et colonnes `credit_decisions.notification_sent_at` / `deadline`) et
`0014_audit_action_vocabulary` (actions du journal utilisées par les blocs E et
F). Le reste de ce document est l'instantané du lot 6 et n'est pas réécrit.

## 2. Lots fonctionnels

### Lot 2B — Personnes physiques

- Service `app/services/eligibility.py`.
- Seuils lus dans `app/referentiel/business_rules_pm_2026_1.json` : âge minimum
  21 ans, âge maximum 62 ans à la souscription et 65 ans à l'échéance,
  domiciliation du salaire 3 mois, ancienneté CDI 12 mois, fonctionnaire 6 mois,
  indépendant 36 mois, couverture du CDD, titre de séjour, défaut 90 jours,
  trois engagements maximum (hors regroupement), plage du produit.
- Un dossier dont une donnée indispensable manque (identité, emploi, revenu,
  adresse, pièce) passe en `incomplet` ; aucune valeur n'est inventée.
- 14 tests aux bornes : `tests/test_lot2b_eligibilite.py`.

### Lot 2C — Gouvernance

- `rule_versions` : version persistée, statut `en_attente`, approbation par un
  rôle distinct de l'auteur, application à `decision_rules` à l'approbation,
  contrainte unique `(rule_code, version)` contre les créations concurrentes,
  chaînage explicite par `parent_version`.
- `derogations` : motif écrit, plafond de 10 points de DTI, approbation par un
  rôle habilité, demandeur ≠ approbateur, refus si le TEG n'est pas conforme.
- Le taux de dérogation compte désormais les dérogations **approuvées**, et non
  les dossiers approuvés.
- Un refus du comité exige un code `R01`–`R14`.
- Tests : `tests/test_lots_2c_2d_4b.py` et parcours de refus.

### Lot 2D — Pièces, KYC, garanties

- Dépôt `POST /customers/{id}/documents/upload` : PDF/JPEG/PNG vérifiés par
  signature binaire, 5 Mo maximum, stockage sous `backend/storage/documents`
  avec un nom UUID, hors racine publique.
- Une pièce **obligatoire** expirée ou rejetée (identité ou justificatif de
  domicile) rend l'analyse non fiable ; une pièce facultative invalide
  (bulletin de salaire, relevé, photo...) ne bloque pas le dossier.
- Un KYC `bloquant` interdit toute décision.
- Co-emprunteur et caution : `POST/GET /loans/{id}/participants`.

### Lot 4B — Suivi, équité, apprentissage

- `POST /lot4b/observed-results` : saisie réservée aux fonctions de suivi,
  journalisée.
- `GET /lot4b/indicators` : indicateurs trimestriels + concordance
  analyste/outil.
- `GET /lot4b/fairness` : taux de refus par segment et produit, seuil de
  fiabilité de 30 dossiers.
- `POST /lot4b/recipe/replay` : exécute réellement le rejeu des 10 entrées du
  jeu de recette et vérifie leur correspondance avec une issue valide du moteur.

## 3. Recette exécutée

```bash
cd backend
./venv/Scripts/python.exe -m pytest -q
python -c "import app.main"
```

- Les tests ciblés 2B (14) et 2C/2D/4B (5) passent, ainsi que 3 tests HTTP
  de bout en bout (versionnement historique et approbation, dérogation, upload,
  participants, résultats observés, indicateurs, équité et rejeu).
- La suite complète a révélé deux régressions dues au caractère obligatoire du
  code de refus ; les appels de test ont été complétés avec un code valide et
  les deux tests repassent.
- Migration 0005 appliquée avec le rôle administrateur.

## 4. Limites à ne pas masquer

- Le bureau de crédit est simulé ; aucun rapport BCEAO/Creditinfo réel.
- PD, LGD et EAD sont des sorties de règles non calibrées et ne sont pas
  présentées comme des probabilités.
- Le rejeu du jeu de recette vérifie les attendus et la cohérence du référentiel,
  pas la réexécution complète des dix dossiers.
- L'échantillon d'équité est signalé comme non fiable en dessous de 30 dossiers.
- L'IA cloud est désactivée par défaut et interdite sur des données réelles.
