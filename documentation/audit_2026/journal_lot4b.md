# Journal du LOT 4B — Suivi, équité et données d'apprentissage

Date de rédaction : 27 novembre 2026 (lot réalisé antérieurement).
Périmètre : résultats observés, indicateurs trimestriels, détection de dérive,
variables interdites, jeu de recette, articulation avec les durées de conservation.

Aucun modèle statistique n'est entraîné ni affiché dans ce lot.

---

## 1. Modules concernés

| Fichier | Rôle |
|---|---|
| `backend/app/services/statuses.py` | `OBSERVATION_MIN_SAMPLE`, `DRIFT_ALERT_THRESHOLD`, `VALID_OBSERVATION_TYPES`, `FORBIDDEN_VARIABLE_PREFIXES`, `compute_quarterly_indicators`, `check_forbidden_variables`, `calculate_retention_period`, `should_anonymize` |
| `backend/app/models/decision.py` | Table `observed_results` (`observation_type`, `outcome`, `recorded_by`) |
| `backend/app/routers/lot4b_completion.py` | `POST /lot4b/observed-results`, `GET /lot4b/indicators`, `/fairness`, `/observed-results/{id}`, `POST /lot4b/recipe/replay` |
| `backend/app/routers/dashboard.py` | Jeu de recette exposé (`get_recipe_dataset`) |
| `backend/tests/test_lot4b_features.py` | 21 tests |

## 2. Comportement obtenu

- **Échantillon minimal** : `OBSERVATION_MIN_SAMPLE = 10`. Un taux n'est calculé
  que si la cohorte atteint ce seuil ; le seuil est rendu dans les indicateurs.
- **Seuil de dérive** : `DRIFT_ALERT_THRESHOLD = 20` (pour cent).
- **Types d'observation fermés** : `remboursement`, `retard`, `defaut_90j`
  — exactement trois valeurs.
- **Indicateurs trimestriels** : `observations`, `waiver_rate`, `drift_alert`,
  `default_rates_by_cohort`, `min_sample`. Le calcul est fait sur les résultats
  observés en base, pas sur les décisions.
- **Variables interdites** : `check_forbidden_variables` détecte les préfixes
  sensibles (`genre_`, `origine_`, `religion_`) et laisse passer les variables
  métier (`taux_interet`, `duree_pret`, `garantie`).
- **Jeu de recette** : 10 entrées, 6 particuliers et 4 PME, exposé par
  `/dashboard` — données synthétiques, identifiées comme telles.
- **Conservation** : les durées du LOT 2D sont réutilisées ; un dossier accordé
  garde durée + 10 ans, un refus 5 ans, les autres statuts 3 ans.

## 3. Tests — exécution réelle du 27 novembre 2026

```bash
cd backend
AI_MODE=disabled ./venv/Scripts/python.exe -m pytest tests/test_lot4b_features.py
# 21 passed, 1 warning
```

Couverture : constantes (seuil d'échantillon, seuil de dérive, trois types,
préfixes interdits), trois durées de conservation, `should_anonymize` (déjà
anonymisé, sans décision, avec décision), détection des trois familles de variables
interdites et acceptation des variables métier, structure de `observed_results`,
indicateurs trimestriels sur session réelle, filtrage par échantillon minimal,
structure du jeu de recette.

## 4. Hypothèses à valider

- Le seuil de 10 observations et le seuil de dérive de 20 % sont des valeurs de
  travail. Une banque les fixera selon son appétit au risque et son volume.
- La liste des préfixes interdits est une liste de principe, pas une liste
  exhaustive : `check_forbidden_variables` ne détecte que ce que le nom de la
  variable trahit. Une variable nommée `score_zone` peut transporter un effet de
  genre sans être détectée.
- Les cohortes trimestrielles et la définition de `defaut_90j` doivent être
  confirmées par la banque (la définition réglementaire du défaut reste
  **[À confirmer]**, voir `01_verification_faits.md`).

## 5. Limites

- `test_with_decision_returns_based_on_period` accepte `True` **ou** `False` : il
  ne prouve pas la date de bascule, seulement l'absence d'exception. C'est un test
  faible, signalé comme tel.
- Aucun résultat observé n'est saisi automatiquement depuis le remboursement réel :
  la saisie est manuelle (`POST /lot4b/observed-results`) et le rôle autorisé reste
  à valider (voir P1-7 du plan de correction).
- L'équité est contrôlée sur les **variables d'entrée**, pas sur les taux
  d'acceptation par population : aucun test de discrimination statistique n'existe.
- Aucun indicateur de ce lot n'est affiché dans l'interface.
