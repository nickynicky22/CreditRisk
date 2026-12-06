# Journal du LOT 2D — Connaissance client, garanties, consentement et rétention

Date de rédaction : 27 novembre 2026 (lot réalisé antérieurement).
Périmètre : sections B (connaissance client), C (bureau de crédit), D (garanties)
et E (données personnelles) du cahier des charges.

Aucune formule financière ni calcul du TEG n'a été modifié.

---

## 1. Modules concernés

| Fichier | Rôle |
|---|---|
| `backend/app/routers/loans.py` | `POST/GET /loans/{id}/client-knowledge`, `POST /loans/{id}/guarantee-validate` |
| `backend/app/routers/customers.py` | Propagation du statut de connaissance vers la fiche client |
| `backend/app/services/statuses.py` | `calculate_retention_period`, `should_anonymize` |
| `backend/app/models/application.py` | Champs de consentement, de rétention et d'anonymisation |
| `backend/app/models/collateral.py` | Prélèvement sur salaire, assurance obligatoire, caution solidaire |
| `backend/tests/test_lot2d_features.py` | 10 tests d'intégration |

## 2. Comportement obtenu

### Section B — Connaissance client

- Vocabulaire **fermé** : `conformes`, `a_complement`, `bloquant`. Toute autre
  valeur (`valide`, `en_attente`, `suspendu`, chaîne vide) est refusée en `422`.
- Le statut et sa référence sont propagés à la fiche client : `GET /customers/{id}`
  rend `client_knowledge_status` et `client_knowledge_reference`.
- `GET /loans/{id}/client-knowledge` rend le statut courant (valeur par défaut du
  modèle tant qu'aucune mise à jour n'a eu lieu).

### Section D — Garanties

- `POST /loans/{id}/guarantee-validate` contrôle trois qualités :
  prélèvement sur salaire (`salary_direct_debit`), assurance obligatoire
  (`mandatory_insurance_fcfa`) et caution solidaire au-delà de 10 000 000 FCFA
  (`joint_guarantee_fcfa`).
- Garantie complète ⇒ `overall_valid = true`, aucune erreur.
- Garantie absente ou partielle ⇒ `overall_valid = false` et erreurs nommant
  explicitement `salary_direct_debit`, `mandatory_insurance`, `joint_guarantee`.
- L'analyse agrégée revenus/charges est rendue avec le statut
  `en_attente_validation` et une note renvoyant à la banque et au dossier : elle
  n'est pas prononcée par l'outil.

### Section E — Données personnelles

- Champs présents sur la demande : `consent_obtained`, `consent_date`,
  `consent_reference`, `data_retention_period`, `anonymization_date`,
  `is_anonymized`.
- **Durées de conservation** : dossier accordé = durée du prêt + 10 ans
  (24 mois ⇒ 12 ans ; 12 mois ⇒ 11 ans) ; dossier refusé = 5 ans fixes ; autres
  statuts = 3 ans par défaut.
- `should_anonymize` rend `true` si la fiche est déjà anonymisée, `false` sans
  décision, et applique sinon la période calculée. Un refus daté de six mois n'est
  pas anonymisé.

## 3. Tests — exécution réelle du 27 novembre 2026

```bash
cd backend
AI_MODE=disabled ./venv/Scripts/python.exe -m pytest tests/test_lot2d_features.py
# 10 passed, 1 warning
```

Couverture : fermeture du vocabulaire (3 valeurs valides, 5 refusées), propagation
vers la fiche client, lecture du statut, validation de garantie complète, garantie
manquante, analyse agrégée, présence des champs de consentement, calcul des trois
durées, purge non déclenchée avant échéance, cohérence de l'export de dossier.

## 4. Hypothèses à valider

- Les durées 10 ans / 5 ans / 3 ans sont **codées en dur** dans
  `calculate_retention_period`. Elles ne proviennent d'aucun texte ivoirien vérifié
  (voir `01_verification_faits.md` : durées de conservation **[À confirmer]**).
  Elles doivent être remplacées par la politique de conservation de la banque.
- Le seuil de caution solidaire de 10 000 000 FCFA et l'exigence d'assurance
  obligatoire sont des paramètres de travail.
- La propagation du statut de connaissance vers la fiche client suppose qu'une
  fiche n'a qu'un statut courant ; l'historique des entretiens n'est pas conservé
  comme tel, seulement la référence.

## 5. Limites

- La **consultation du bureau de crédit** (section C) n'a pas de test dédié dans ce
  fichier. Le comportement attendu — consultation obligatoire, blocage si la source
  est indisponible — n'est donc **pas prouvé** par les tests du LOT 2D et doit être
  vérifié avant d'être présenté comme livré.
- Aucun connecteur réel à un bureau de crédit n'existe : il n'y a ni contrat, ni
  base légale vérifiée (voir `01_verification_faits.md`, « bureaux d'information sur
  le crédit » **[À confirmer]**).
- L'anonymisation n'est pas outillée par une tâche planifiée : seule la fonction de
  décision existe.
- Aucun écran ne présente la validation de garantie ni les durées de conservation.
