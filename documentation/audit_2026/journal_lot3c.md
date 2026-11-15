# Journal du LOT 3C — Personnes morales : parcours complet

Date : 4 novembre 2026.
Périmètre : parcours d'un dossier d'entreprise de la création à la décision,
avec analyse par exercice, rapport PDF distinct, délégations par montant,
double validation et séparation des deux segments dans la recherche,
l'historique et le tableau de bord.

---

## 1. Fichiers créés ou modifiés

| Fichier | Rôle |
|---|---|
| `backend/app/models/delegation.py` | `delegation_rules` (plafonds par rôle et par segment) et `application_validations` (rangs 1 et 2, validateurs distincts). |
| `backend/scripts/migrations/0007_lot3c_parcours_personnes_morales.sql` | Création des deux tables, jeu de règles provisoires, droits du compte applicatif. |
| `backend/scripts/migrations/0007_lot3c_parcours_personnes_morales_rollback.sql` | Descente de la migration. |
| `backend/app/services/delegations.py` | Lecture des règles actives, contrôle du montant, de l'agence et de la séparation des tâches, validations distinctes. |
| `backend/app/services/company_report.py` | Rapport PDF natif des personnes morales (ReportLab). |
| `backend/app/services/business_analysis.py` | Ajout de la section `exercises` : ratios par exercice, données manquantes par exercice, statut de certification. |
| `backend/app/services/statuses.py` | Rôle `pme_director`, transition `en_revue → en_attente_validation` pour le superviseur. |
| `backend/app/routers/loans.py` | Détail PM, analyse de dossier, historique, décision PM en deux temps, garde-fou de transition, rapport PDF. |
| `backend/app/routers/dashboard.py` | Indicateurs séparés par type de client, score moyen des particuliers seulement, compteur de secondes validations. |
| `backend/app/routers/customers.py` | Filtre `client_type` sur la liste des clients. |
| `backend/app/schemas/application.py` | Champs PM du résultat d'instruction, ligne de liste enrichie. |
| `backend/app/schemas/user.py` | Rôle `pme_director`. |
| `backend/app/auth/access.py` | Visibilité globale de la direction PME. |
| `backend/tests/conftest.py` | Comptes `pme_director`, `pme_director_2`, `committee_2` ; amorçage des règles de délégation de test. |
| `backend/tests/test_lot3c_parcours.py` | 11 tests de bout en bout (parcours, délégations, transitions, segments, tableau de bord). |
| `frontend/src/types/index.ts` | Types analyse PM, validations, délégation, historique, tableau de bord. |
| `frontend/src/pages/LoanDetailPage.tsx` | Vue PM : ratios par exercice, règles, alertes, données manquantes, 1/2 et 2/2, délégation, PDF. |
| `frontend/src/pages/LoanNewPage.tsx` | Résultat PM distinct, sans `CreditDNA` ni score. |
| `frontend/src/pages/LoansListPage.tsx` | Recherche, filtre type de client, nom et segment explicites. |
| `frontend/src/pages/CustomersListPage.tsx` | Filtre particuliers / entreprises. |
| `frontend/src/pages/DashboardPage.tsx` | Deux blocs de portefeuille, score moyen réservé aux particuliers. |
| `frontend/src/context/AuthContext.tsx` | `pme_director` reconnu comme décideur (le plafond reste contrôlé par l'API). |
| `backend/requirements.txt` | `reportlab==4.2.5`. |

---

## 2. Délégations par montant

Les plafonds ne sont **pas** écrits dans le code : ils sont lus dans
`delegation_rules`, avec une date d'effet et une référence d'approbation.
La règle active la plus étroite qui couvre le montant est retenue.

| Rôle | Libellé métier | Montant minimum | Plafond | Double validation |
|---|---|---:|---:|---|
| `supervisor` | Directeur d'agence | 0 | 20 000 000 FCFA | oui |
| `pme_director` | Direction PME | 0 | 150 000 000 FCFA | oui |
| `credit_committee` | Comité de crédit | 0 | sans plafond | oui |

Valeurs **provisoires** de la banque fictive, enregistrées avec la référence
« Hypothèses LOT 3C — à approuver par le comité de crédit ». Elles sont
modifiables sans redéploiement du code, par une nouvelle ligne ou une
désactivation de l'ancienne.

Règles de périmètre :
- un superviseur ne décide que dans l'agence du dossier ;
- la direction PME et le comité ont une compétence transversale ;
- l'administrateur ne décide jamais ;
- le saisisseur et l'auteur de l'instruction ne peuvent pas valider ;
- un même utilisateur ne peut pas signer les deux validations.

Aucune règle `personne_physique` n'est créée : le parcours des particuliers
continue d'utiliser `DECISION_ROLES` et `ensure_decision_perimeter`, sans lire
`delegation_rules`.

---

## 3. Double validation

La machine à états du LOT 2 est réutilisée. Le parcours d'entreprise ajoute :

1. `en_revue → en_attente_validation` à la **première** validation ;
2. `en_attente_validation → approuve|refuse` à la **seconde**.

La première validation enregistre un avis mais ne prononce pas la décision.
La seconde, par une autre personne, enregistre la décision finale et crée
`credit_decisions` avec l'instantané de l'analyse (`rules_snapshot`) et les
codes de règles appliqués.

La double validation est obligatoire **même pour un refus**. Elle ne peut pas
être contournée :
- `POST /loans/{id}/transition` refuse `en_attente_validation`, `approuve` et
  `refuse` pour une personne morale ; ces changements passent uniquement par
  `POST /loans/{id}/committee-decision` ;
- le même validateur est refusé en 403 ;
- une seconde validation sans première validation est refusée en 409 ;
- toute décision hors plafond est refusée en 403 avant d'écrire quoi que ce
  soit.

---

## 4. Analyse affichée et rapport

`GET /loans/{id}` renvoie désormais, pour une personne morale :
- `company_analysis.exercises` : ratios par exercice (DSCR, dette nette / EBE,
  fonds propres / bilan, BFR en jours, croissance, marge, liquidité,
  concentration), avec statut, unité, formule et données manquantes ;
- `rules`, `alerts`, `missing_data`, `limits` et `score_notice` ;
- `validations` (rang 1 et 2) et `delegation` pour l'utilisateur courant ;
- `affordability = null`, `score_final = 0`, aucun `CreditDNA`.

Le DSCR par exercice est indicatif : il rapporte l'EBE de l'exercice à
l'annuité totale du dossier (engagements en cours + nouvelle demande). Cette
limite est écrite dans le rapport et dans l'interface.

Deux rapports distincts sont produits par `GET /loans/{id}/report` :
- **personne morale** : PDF natif (`application/pdf`) construit avec ReportLab,
  contenant les ratios par exercice, les règles, les alertes, les données
  manquantes, les deux validations et les limites ;
- **personne physique** : vue HTML imprimable du LOT 2, inchangée.

Le PDF est protégé par le même contrôle de périmètre que la lecture du dossier.

---

## 5. Séparation des segments

| Surface | Particuliers | Entreprises |
|---|---|---|
| Analyse | `AffordabilityAssessment`, `CreditScore`, DTI/PTI | ratios par exercice, aucun score unique |
| Décision | `DECISION_ROLES`, une décision | double validation, `delegation_rules` |
| Rapport | HTML imprimable | PDF natif |
| Liste / recherche | `client_type` exposé et filtrable | idem |
| Tableau de bord | score moyen et risques | compteurs, 2e validation, aucun score agrégé |
| Historique | transitions | transitions + validations |

Un dossier d'entreprise ne crée ni `AffordabilityAssessment` ni `CreditScore`.
Un directeur PME ne peut pas décider un dossier de particulier : il n'est pas
dans `DECISION_ROLES`, et la voie entreprise n'est appelée que si le client est
une personne morale.

---

## 6. Tests

```bash
cd backend
venv/Scripts/python.exe -m pytest tests/test_lot3c_parcours.py -p no:warnings -q
# 11 passed

venv/Scripts/python.exe -m pytest -p no:warnings -q
# 162 passed
```

```bash
cd frontend
npm run build
# tsc -b && vite build : succès
```

La migration `0007` a également été exécutée puis annulée dans un schéma
PostgreSQL isolé (`creditrisk_migration_check`), avec les tables minimales
`users` et `loan_applications` : création des deux tables, trois règles
seedées (20 M / 150 M / sans plafond), puis descente vérifiée. Le schéma
temporaire a été supprimé. Cela valide le SQL, sans toucher au schéma `public`.

Les tests 3C couvrent :
- création → `en_revue` → première validation → seconde validation → `approuve` ;
- refus d'une transition générique vers `en_attente_validation`, `approuve` ou
  `refuse` ;
- refus hors délégation à 30 M (superviseur) et à 200 M (direction PME) ;
- double validation d'un refus ;
- plafond modifié en base, pour prouver que le code ne contient pas 20 M/150 M ;
- dossier incomplet lisible (correction du 500) et non décidable ;
- directeur PME refusé sur un dossier particulier ;
- rapport PM en PDF, rapport PP toujours en HTML ;
- tableau de bord et recherche séparés.

---

## 7. Limites et points à valider

1. **Valeurs de délégation provisoires** : 20 M / 150 M / sans plafond sont des
   hypothèses de la banque fictive, pas une règle prudentielle validée.
2. **Migrations non appliquées à la base de développement** : le schéma
   `public` ne contient ni les tables du LOT 3A (`company_profiles`,
   `company_financials`) ni celles du LOT 3C (`delegation_rules`,
   `application_validations`). Le compte applicatif n'a pas de droit `CREATE`
   sur `public`. Exécuter `scripts/migrate.ps1` avec le compte propriétaire
   (`postgres`) : le script sauvegarde la base puis applique `0006` et `0007`.
   Les tests passent car ils utilisent le schéma isolé `creditrisk_test`.
3. **Rapport PDF** : `reportlab` a été ajouté aux dépendances et installé dans
   le virtualenv. Le rendu visuel du PDF n'a pas été ouvert dans un lecteur ;
   les tests vérifient le type MIME, l'en-tête `%PDF` et la taille.
4. **Pas de nouveau rôle dans l'interface d'administration** : la création d'un
   compte `pme_director` passe par l'API `POST /users` (le schéma l'accepte) ;
   aucun écran dédié n'a été ajouté dans ce lot.
5. **Convergence des deux avis** : la seconde validation enregistre la décision
   finale. Si les deux avis divergent (accord puis refus, ou l'inverse), le
   second prime ; aucun workflow d'escalade n'est implémenté. À trancher par la
   banque.
6. **DSCR par exercice** : l'annuité historique de chaque exercice n'est pas
   reconstituée ; le dénominateur est celui du dossier. Le ratio est indicatif.
7. **Concentration par exercice** : seuls les trois premiers clients de chaque
   exercice sont saisis ; moins de trois clients rend la valeur partielle.

---

## 8. Migration

```powershell
cd backend\scripts
.\migrate.ps1
```

Ordre appliqué : `0001`, `0002`, `0002_neutraliser_pd_max`, `0003`, `0006`,
puis `0007`. La migration est idempotente et ne modifie aucune donnée des
personnes physiques.
