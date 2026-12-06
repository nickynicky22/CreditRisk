# Journal du LOT 3A — Personnes morales : modèle et saisie

Date de rédaction : 27 novembre 2026 (lot réalisé antérieurement).
Périmètre : distinction personne physique / personne morale, unicité RCCM et NIF,
représentants légaux et bénéficiaires effectifs, états financiers, engagements,
garanties, top 3 clients, justificatifs, règle d'incomplétude, cloisonnement.

Aucune formule financière n'a été modifiée.

---

## 1. Modules concernés

| Fichier | Rôle |
|---|---|
| `backend/app/routers/customers.py` | Création et sous-ressources : `stakeholders`, `financials`, `top-clients`, `commitments`, `documents`, changement de statut de pièce |
| `backend/app/models/customer.py` | Champs personne morale (RCCM, NIF, forme juridique, secteur, effectif) et parties prenantes |
| `backend/app/models/customer_profile.py` | États financiers, engagements, top clients |
| `backend/app/schemas/customer.py` | Contrats de saisie et de lecture |
| `backend/tests/test_lot3a_personnes_morales.py` | 10 tests d'intégration |

Historique de migration : les scripts SQL `0006_lot3a_personnes_morales.sql` et
`0007_lot3c_parcours_personnes_morales.sql` (et leurs rollbacks) ont été **retirés**
au profit de la chaîne Alembic unique (bloc D, révision
`0012_legacy_convergence`). Il n'existe donc plus deux sources de schéma.

## 2. Comportement obtenu

- **Distinction explicite** : `client_type = personne_morale` pour une entreprise,
  `personne_physique` pour un particulier. Le parcours particulier est intact
  (test dédié : création avec `first_name`/`last_name`, `client_type` correct).
- **Unicité stricte** : même RCCM ou même NIF ⇒ `409`, avec
  `detail.existing_customer_id` et `detail.criterion` valant `RCCM` ou `NIF`. La
  comparaison est normalisée : casse et tirets différents sont reconnus comme un
  doublon (`ci-abj-2023-b-…` égale `CI-ABJ-2023-B-…`).
- **Parties prenantes** : au moins un représentant légal exigé (`422` sinon) ;
  somme des parts détenues > 100 % refusée (`422`), le message citant « 100 ».
- **États financiers** : 13 agrégats par exercice (CA, EBITDA, EBIT, amortissements,
  charges financières, résultat net, capitaux propres, total bilan, dette
  financière, trésorerie, stocks, créances clients, dettes fournisseurs), avec
  `certification_status` et `data_source`. Trois exercices sont acceptés et rendus
  dans l'ordre de saisie.
- **Valeur manquante jamais inventée** : retirer un agrégat d'un exercice rend la
  création `422`. Aucune valeur de remplacement n'est produite.
- **Règle d'incomplétude** : une entreprise sans états financiers complets crée un
  dossier au statut `incomplet` avec `analysis_reliable = false` ; avec trois
  exercices complets, le dossier passe `en_revue`.
- **Sous-ressources** : `GET /customers/{id}/stakeholders`,
  `/financials`, `/top-clients`, `/commitments`, `/documents` rendent les
  collections saisies (2 parties prenantes, 3 exercices, 3 top clients,
  1 engagement, 1 pièce dans le jeu de test).
- **Cycle de vie d'une pièce** : `recu` → `verifie` → `rejete` → `expire` via
  `PATCH /customers/{id}/documents/{doc_id}/status`, avec notes de vérification
  conservées.
- **Cloisonnement** : le superviseur d'une autre agence reçoit `403` sur la fiche
  entreprise (règle du LOT 1, non contournée par le LOT 3A).

## 3. Tests — exécution réelle du 27 novembre 2026

```bash
cd backend
AI_MODE=disabled ./venv/Scripts/python.exe -m pytest tests/test_lot3a_personnes_morales.py
# 10 passed, 1 warning
```

## 4. Hypothèses à valider

- Le seuil de trois exercices et la liste des 13 agrégats sont des choix de
  conception, inspirés du SYSCOHADA. La banque doit confirmer la liasse qu'elle
  exige réellement.
- `certification_status` et `data_source` sont des vocabulaires de travail.
- La règle « pas d'états financiers ⇒ dossier incomplet » est une règle produit,
  pas une règle prudentielle vérifiée.
- La détection de doublon RCCM/NIF est normalisée mais ne remplace pas un
  rapprochement avec le registre du commerce.

## 5. Limites

- **Aucune analyse financière** n'est produite à partir de ces états : pas de
  ratios, pas de DSCR, pas de BFR, pas de notation. Le LOT 3B couvre les ratios
  (`test_lot3b_ratios.py`) ; le LOT 3A ne livre que la donnée.
- Rien n'empêche la saisie d'un exercice incohérent (EBITDA supérieur au CA, par
  exemple) : seuls les champs obligatoires et la somme des parts sont contrôlés.
- Aucun écran de saisie des états financiers n'existe dans l'interface : la fiche
  client (bloc F) affiche l'identité et les pièces, pas les exercices.
