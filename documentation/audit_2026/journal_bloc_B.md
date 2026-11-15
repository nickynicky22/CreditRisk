# Journal des modifications — Bloc B (capacité de remboursement)

Date : 15 novembre 2026.
Périmètre : lot 2B. **Aucune formule du TEG n'a été modifiée** ; les tests TEG
existants passent sans changement de résultat.

## 1. Fichiers créés

| Fichier | Rôle |
|---|---|
| `backend/tests/test_lot2b_affordability.py` | 23 tests : cas de référence, bornes 0,40/0,33/0,45, 0/1/3 personnes à charge, reste à vivre à l'unité près, données manquantes, référentiel modifié, chocs, parcours HTTP |
| `backend/alembic/versions/0010_lot2b_affordability_segment.py` | colonne `convention_employeur` et traçabilité du calcul |
| `documentation/audit_2026/journal_bloc_B.md` | présent journal |

## 2. Fichiers modifiés

| Fichier | Modification |
|---|---|
| `backend/app/referentiel/business_rules_pm_2026_1.json` | paramètres de segment structurés : DTI, PTI, taux de retenue variables/indépendant, reste à vivre de base et par personne |
| `backend/app/services/business_referential.py` | lecture et validation des paramètres de segment, exposés comme source unique |
| `backend/app/services/affordability.py` | seuils reçus du référentiel, revenu retenu, reste à vivre complet, dossier incomplet, chocs par segment |
| `backend/app/services/decision_engine.py` | profil de revenu, revenus variables, personnes à charge et minimum fournis au calcul ; approbation interdite si dossier incomplet |
| `backend/app/services/risk_models.py` | seuil de DTI reçu en paramètre, plus de constante |
| `backend/app/models/customer_profile.py`, `models/application.py` | `convention_employeur` et colonnes de traçabilité |
| `backend/app/schemas/customer.py`, `schemas/application.py` | saisie fixe/variable, convention employeur, exposition du détail et des chocs |
| `backend/app/routers/loans.py` | exposition des quatre scénarios de choc |
| `backend/app/config.py`, `backend/.env.example` | suppression de `DEFAULT_DTI_MAX`, double source inutilisée |
| `backend/tests/test_lot2_teg.py` | appels adaptés à la nouvelle signature, formules et résultats inchangés |
| `frontend/src/types/index.ts`, `pages/LoanDetailPage.tsx`, `pages/LoanNewPage.tsx` | affichage du profil, du minimum de reste à vivre, des manques et des chocs |
| `frontend/src/components/StressScenarios.tsx` | tableau accessible des quatre scénarios |

## 3. Tests avant / après

### Avant correction

Commande : `cd backend && ./venv/Scripts/python.exe -m pytest tests/test_lot2b_affordability.py -q`

Résultat réel : **échec de collecte** — `ImportError: cannot import name 'run_stress_scenarios'`.

### Après correction

| Exécution | Résultat réel |
|---|---|
| tests du bloc B seuls | **23 réussis, 0 échec** |
| suite complète sans `AI_MODE` | **298 tests collectés, sortie 0** |
| suite complète avec `AI_MODE=disabled` | sortie 1, **2 échecs** : les deux tests du bloc C, inchangés |
| build frontend (`npm run build`) | réussi |

Le test HTTP crée un client salarié à 200 000 FCFA, un prêt de 1 500 000 FCFA
sur 24 mois à 10 % et vérifie : DTI **0,3461**, segment `salarie`,
`data_complete = true`, minimum 70 000 FCFA, conformité vraie, quatre scénarios
de choc exposés. Le statut final reste `kyc_incomplete` dans ce jeu de test
(l'identité n'y est pas vérifiée) : la capacité est conforme, la décision ne
l'est pas encore, ce qui est le comportement attendu.

## 4. Comportement obtenu

- **Sans segment** : dossier incomplet (`employment.segment`), aucune conformité.
- **Salarié** : seuil 0,40 ; le cas de référence passe.
- **Indépendant** : seuil 0,33 ; moyenne 12 mois × 70 %, ou dossier incomplet si
  la moyenne manque.
- **Convention employeur** : seuil 0,45 ; champ `convention_employeur` ajouté.
- **Reste à vivre** : revenu retenu − charges fixes − dettes existantes −
  nouvelle mensualité (assurance comprise), comparé à 70 000 + 30 000 par
  personne à charge.
- **Bornes** : conformité à exactement 0,40 / 0,33 / 0,45 ; refus au-delà.
- **Reste à vivre** : conformité à exactement le minimum ; refus un FCFA en dessous.
- **Donnée manquante** : `data_complete = false`, liste des manques, revue humaine.
- **Référentiel** : modifier `dti_max` dans le JSON change le résultat sans
  toucher au code (test dédié).
- **Chocs** : baisse de revenu 10 % / 20 %, hausse des charges 10 %, affichés à
  titre informatif ; aucun impact sur la décision.

## 5. Avance sur salaire, découvert, différé, prorata

| Élément | Constat | Décision |
|---|---|---|
| Avance sur salaire, découvert | règles `PRODUIT_AVANCE_SALAIRE` et `PRODUIT_DECOUVERTE` présentes dans le référentiel, mais aucune valeur de `loan_purpose` ne permet de les choisir | **reporté** : la définition du produit (plafond, durée, garantie) est une décision bancaire ; aucune règle n'est inventée |
| Différé | `grace_period_months` existe en base, n'est utilisé ni par l'échéancier ni par le TEG | **reporté** : l'implémenter changerait l'échéancier donc le TEG validé ; à valider par la banque |
| Prorata de la première échéance (base 365) | absent de `build_schedule` | **reporté** pour la même raison : le TEG de référence ne doit pas changer |

Ces trois reports sont des limites explicites, pas des conformités supposées.

## 6. Migration

Révision `0010_lot2b_affordability` (tête Alembic). Elle n'a **pas pu être
appliquée à la base de développement** : le rôle applicatif `creditrisk_app`
n'est pas propriétaire des tables (`InsufficientPrivilege` sur
`customer_employment`). C'est conforme à la documentation : la migration doit
être lancée avec le rôle propriétaire.

Commande à exécuter avec le rôle administrateur :

```bash
cd backend
DATABASE_URL='postgresql+psycopg2://<proprietaire>:<mot_de_passe>@localhost:5432/creditrisk_ai' \
  python -m alembic upgrade head
```

Les tests utilisent le schéma isolé `creditrisk_test`, reconstruit depuis les
modèles : ils ne dépendent pas de cette migration.

## 7. Ce qui n'a pas pu être vérifié

- Application de la migration 0010 sur la base de développement (privilèges).
- Exécution de la CI GitHub.
- Rendu visuel des nouveaux écrans : le frontend compile, mais aucun écran n'a
  été ouvert.

## 8. Hypothèses prises (à valider par la banque)

- `monthly_income_fcfa` est le revenu total ; à défaut de répartition, la partie
  variable vaut `bonuses_commissions + overtime` et la partie fixe le reste.
- Indépendant : moyenne 12 mois × 70 %, sans repli sur le revenu mensuel.
- Barème de reste à vivre identique pour les trois segments : 70 000 + 30 000
  par personne à charge.
- Les chocs restent informatifs.

## 9. Commandes à relancer

```bash
cd backend
./venv/Scripts/python.exe -m pytest tests/test_lot2b_affordability.py -q
./venv/Scripts/python.exe -m pytest -q
python -m alembic heads

cd ../frontend
npm run build
```
