# Journal du LOT 2C — Gouvernance des règles, dérogations et délégations

Date de rédaction : 27 novembre 2026 (lot réalisé antérieurement).
Périmètre : versions de règles approuvées, dérogations plafonnées, délégations,
codes de refus, concordance analyste/outil.

Aucune formule financière n'a été modifiée. Le calcul du TEG reste celui du P0-6.

---

## 1. Modules concernés (vérifiés dans le dépôt)

| Fichier | Rôle |
|---|---|
| `backend/app/routers/lot2c_governance.py` | Endpoints `/lot2c` : versions, approbation, dérogations, codes de refus, contrôle de délégation |
| `backend/app/services/rule_versioning.py` | Création et approbation d'une version, application au référentiel opérationnel |
| `backend/app/services/derogations.py` | Enveloppe de 10 points, motif écrit, séparation des tâches, blocage usure |
| `backend/app/services/lot2c_governance.py` | Plafonds de délégation, codes de refus fermés, personnes liées |
| `backend/app/services/tracking.py` | Concordance décision analyste / décision outil |
| `backend/app/models/lot_versions.py`, `models/governance.py`, `models/delegation.py` | Tables de versions, de dérogations et de délégations |
| `backend/app/schemas/lot2c.py` | Contrats d'entrée/sortie |
| `backend/tests/test_lots_2c_2d_4b.py` | 8 tests de règles pures |
| `backend/tests/test_rule_versions_unique.py`, `test_rule_registry.py` | Unicité et cohérence du registre |

Endpoints exposés : `POST /lot2c/version` et `/lot2c/versions`,
`GET /lot2c/versions/{rule_code}`, `POST /lot2c/versions/{id}/approve`,
`POST /lot2c/derogations`, `GET /lot2c/derogations/{application_id}`,
`POST /lot2c/derogations/{id}/approve`, `POST /lot2c/refus-code`,
`POST /lot2c/delegation/check`.

## 2. Comportement obtenu

### Versions de règles

- Une version porte un code de règle, un numéro, un seuil, un opérateur, une date
  d'effet, un auteur et un statut `en_attente`.
- **Création** réservée à `risques` et `risk_manager`. L'administrateur technique
  ne fixe pas les seuils (`403`).
- **Approbation** réservée à `supervisor`, `credit_committee`, `direction_regionale`,
  `risques`. Le créateur ne peut pas approuver sa propre version (`403`).
- Une version déjà traitée est refusée en `409` ; une date d'effet future empêche
  l'approbation (`409`) ; un doublon `(rule_code, version)` est tranché par la
  contrainte et rendu en `409`.
- À l'approbation, la version est recopiée dans `decision_rules` (seuil, opérateur,
  blocage, date d'effet, auteur, approbateur, `rule_version_id`). Les anciennes
  versions ne sont pas supprimées : elles restent consultables.

### Dérogations

- Plafond **10 points de DTI** (`MAX_DEROGATION_POINTS`), vérifié deux fois : à la
  demande et à l'approbation.
- Une dérogation ne peut pas **réduire** le DTI (`422`).
- Motif écrit obligatoire, **au moins 20 caractères**.
- Statut du dossier restreint à `en_revue`, `en_analyse` ou `en_attente_validation`
  (`409` sinon) ; DTI initial indisponible ⇒ `422`.
- Demande ouverte à `analyst`, `supervisor`, `pme_director`, `credit_committee`,
  `risques` (et libellés français équivalents) ; approbation réservée à
  `supervisor`, `credit_committee`, `risques`, `direction_regionale`.
- **Séparation des tâches** : le demandeur ne peut pas approuver sa dérogation.
- **Usure** : un dossier dont `usury_rate_compliant = false` ne peut faire l'objet
  d'aucune dérogation d'approbation (`409`).
- Chaque demande et chaque approbation écrit une ligne d'audit (`INSERT`,
  `APPROVE`) avec l'ancien et le nouveau statut.

### Délégations et refus

- `DelegationEnforcement.check_delegation` refuse un analyste au-delà de son
  plafond et indique le rôle suivant (`directeur_agence`) ; un superviseur dans son
  plafond est accepté.
- Codes de refus **fermés** : `R01` à `R14` acceptés, `R15` refusé — aucun libellé
  libre.
- `concordance()` compare la décision de l'analyste à celle de l'outil, sans
  sensibilité à la casse ; une décision absente rend `None` (non comparable), jamais
  « concordante ».

## 3. Tests — exécution réelle du 27 novembre 2026

```bash
cd backend
AI_MODE=disabled ./venv/Scripts/python.exe -m pytest tests/test_lots_2c_2d_4b.py
# 8 passed, 2 warnings (dépréciation Starlette sur HTTP_422, sans effet)
```

Couverture : plafond à 10 points, refus d'une baisse de DTI, constance du plafond,
rôles distincts de création et d'approbation, refus de l'admin à la création,
délégation hors plafond et dans le plafond, fermeture des codes de refus, concordance.

## 4. Hypothèses à valider

- Le plafond de 10 points et le seuil de 20 caractères du motif sont des choix de
  conception, pas une règle bancaire vérifiée.
- La liste des rôles demandeurs et approbateurs est une répartition proposée. La
  banque doit confirmer qui peut déroger et qui approuve.
- Les plafonds de délégation par rôle sont des valeurs de travail.
- La liste `R01`–`R14` doit être confrontée à la nomenclature de refus de la banque.

## 5. Limites

- Les tests du fichier `test_lots_2c_2d_4b.py` sont des tests de règles pures, sans
  base : ils ne prouvent pas le parcours HTTP complet des versions et dérogations.
  Les parcours sont couverts par `test_lot_http_endpoints.py` et
  `test_lot2e_complements.py`.
- Aucune interface de gestion des versions de règles n'existe à ce jour ; le
  panneau de dérogations (bloc F) couvre la demande et l'approbation, pas les
  versions.
