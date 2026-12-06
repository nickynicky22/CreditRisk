# Journal du LOT 2B — Capacité de remboursement par segment

Date de rédaction : 27 novembre 2026 (lot réalisé antérieurement, commit `f6ac9b1`).
Périmètre : seuils de DTI par segment lus dans le référentiel versionné, reste à
vivre, données manquantes, scénarios de choc, affichage dans le dossier.

Aucune formule du TEG n'a été modifiée : le TAEG actuariel (`app/services/pricing.py`)
reste celui du P0-6. Le LOT 2B agit en aval, sur la capacité de remboursement.

---

## 1. Fichiers du lot

Commit : `f6ac9b1 — feat(lot2b): appliquer les seuils du référentiel à la capacité`.

| Fichier | Rôle |
|---|---|
| `backend/alembic/versions/0010_lot2b_affordability_segment.py` | Colonnes du segment et du profil de revenu sur l'évaluation de capacité |
| `backend/app/services/affordability.py` | Calcul réécrit : référentiel, revenus retenus, reste à vivre, données manquantes, chocs |
| `backend/app/services/business_referential.py` | Chargement du référentiel (`business_rules_pm_2026_1.json`), accès aux segments |
| `backend/app/referentiel/business_rules_pm_2026_1.json` | Seuils `dti_max`, minimum de reste à vivre, abattement des revenus variables |
| `backend/app/services/decision_engine.py` | Choix du segment depuis l'emploi, transmission à la capacité, profil de revenu |
| `backend/app/services/risk_models.py` | Le score indicatif ne contredit plus la capacité |
| `backend/app/models/application.py`, `models/customer_profile.py` | Champs de segment et de revenu |
| `backend/app/schemas/application.py`, `schemas/customer.py` | Contrat d'API (segment, DTI, minimum de reste à vivre) |
| `backend/app/routers/loans.py` | Exposition du segment et des scénarios dans la réponse du dossier |
| `backend/tests/test_lot2b_affordability.py` | 23 tests |
| `frontend/src/components/StressScenarios.tsx` | Affichage des quatre scénarios |
| `frontend/src/pages/LoanDetailPage.tsx`, `LoanNewPage.tsx`, `types/index.ts` | Segment, reste à vivre, scénarios |

## 2. Comportement obtenu

- **Cas de référence** — 200 000 FCFA de revenu, 1 500 000 demandés sur 24 mois à
  10 % : DTI **0,3461**, minimum de reste à vivre **70 000 FCFA**, dossier conforme
  pour un salarié.
- **Trois seuils, un par segment**, lus dans le référentiel (jamais écrits dans le
  code) : `salarie` 0,40, `indépendant` 0,33, `convention_employeur` 0,45. Le même
  dossier à 0,40 de DTI passe pour un salarié et échoue pour un indépendant.
- **Reste à vivre** : minimum de 70 000 FCFA, plus 30 000 par personne à charge
  (0 → 70 000 ; 1 → 100 000 ; 3 → 160 000). L'égalité exacte au minimum est
  conforme ; un FCFA de moins ne l'est pas.
- **Données manquantes** : segment, revenu, nombre de personnes à charge ou moyenne
  sur 12 mois d'un indépendant absents ⇒ `data_complete = false` et
  `meets_affordability_condition = false`. Un dossier incomplet n'est **jamais**
  conforme par défaut.
- **Revenus retenus** : indépendant = 70 % de la moyenne 12 mois ; revenus variables
  = 70 % de leur montant, le fixe étant retenu à 100 %.
- **Quatre scénarios de choc** : `normal`, `baisse_revenu_10`, `baisse_revenu_20`,
  `hausse_charges_10`. Ils sont **informatifs** : un choc qui échoue ne change pas
  la décision principale.
- **Aucun seuil en dur** : un test parcourt tout `app/` et échoue si `0.33`, `0.40`
  ou `0.45` y apparaît. Modifier le référentiel change le résultat sans toucher au
  code (test dédié avec un référentiel altéré à 0,30).

## 3. Tests — exécution réelle du 27 novembre 2026

```bash
cd backend
AI_MODE=disabled ./venv/Scripts/python.exe -m pytest tests/test_lot2b_affordability.py
# 23 passed, 1 warning
```

Le parcours HTTP du même fichier crée le client et le dossier comme le fait
l'interface et vérifie `segment = "salarie"`, `dti_ratio = 0.3461`, le minimum de
70 000 FCFA et les quatre scénarios. Dans ce jeu de test l'identité n'est pas
vérifiée : le moteur rend `kyc_incomplete`, jamais une approbation — c'est le
comportement attendu, pas un échec.

## 4. Hypothèses à valider

- Les valeurs 0,40 / 0,33 / 0,45 et le barème de 30 000 FCFA par personne à charge
  sont ceux du référentiel `business_rules_pm_2026_1.json`. **La banque doit
  approuver ce référentiel** : ce sont ses seuils, pas ceux du code.
- Le rattachement du segment depuis la situation d'emploi (salarié et fonctionnaire
  → `salarie` ; indépendant et informel → `indépendant` ; convention d'entreprise
  → `convention_employeur`) est une hypothèse de conception.
- L'abattement de 70 % sur les revenus variables et la moyenne 12 mois est une
  pratique prudente, non une règle réglementaire vérifiée.

## 5. Limites

- Les scénarios de choc ne sont pas une stress-test réglementaire : ils ne
  modifient ni la décision ni le provisionnement.
- Aucun contrôle visuel de l'interface n'a été fait dans ce lot ; le composant
  `StressScenarios` a été compilé, pas parcouru dans un navigateur.
- Le référentiel est un fichier livré avec le code ; sa modification en production
  passe par une version de règles approuvée (LOT 2C), pas par l'édition du fichier.
