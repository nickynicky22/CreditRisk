# Livrable 3 — Matrice des rôles et permissions

**Projet** : CreditRisk AI.
**Date** : 6 décembre 2026.
**Étapes couvertes** : 2.3 définir les rôles, 2.4 définir les permissions.

**Source de vérité** : `backend/app/auth/access.py`,
`backend/app/auth/dependencies.py`, `backend/app/config.py`,
`backend/app/routers/users.py`. Cette matrice décrit **ce que le code
applique**, pas une intention.

---

## 1. Les onze rôles

| Rôle | Fonction | Périmètre de lecture | Particularité |
|---|---|---|---|
| `analyst` | Chargé de clientèle | Ses fiches et dossiers créés ou soumis | Seul rôle qui saisit |
| `supervisor` | Superviseur d'agence | Son agence | Décide dans son agence |
| `pme_director` | Direction PME | Global | Seconde validation entreprise |
| `credit_committee` | Comité de crédit | Global | Décide les dossiers en revue |
| `back_office` | Back-office | Son agence | Saisit le remboursement |
| `compliance_officer` | Conformité / LBC-FT | Global | KYC, export DSAR |
| `risques` | Risques | Global, lecture seule | Crée les versions de règles |
| `controle_interne` | Contrôle permanent | Global, lecture seule | Contrôle et rejeu |
| `auditor` | Audit interne | Global, lecture seule | Preuve et rejeu |
| `direction` | Direction générale | Agrégats uniquement | Aucun nominatif |
| `admin` | Administration technique | Aucun contenu | Comptes et configuration |

**Écart à corriger** : le `README.md` racine annonce encore 5 rôles ; le code
en gère 11. La documentation de référence est celle-ci.

---

## 2. Périmètre de lecture

| Rôle | Clients | Dossiers | Agrégats | Journal d'audit |
|---|---|---|---|---|
| `analyst` | Les siens | Les siens | Limités à son périmètre | Non |
| `supervisor` | Son agence | Son agence | Son agence | Non |
| `pme_director` | Global | Global | Global | Non |
| `credit_committee` | Global | Global | Global | Non |
| `back_office` | Son agence | Son agence | Non | Non |
| `compliance_officer` | Global | Global | Global | Oui |
| `risques` | Global | Global | Global | Oui |
| `controle_interne` | Global | Global | Global | Oui |
| `auditor` | Global | Global | Global | Oui |
| `direction` | Aucun | Aucun | Global | Non |
| `admin` | Aucun | Aucun | Aucun | Non |

Règles transversales :

- **Personnes liées** (`is_related_party`) : visibles uniquement pour
  `compliance_officer`, `auditor`, `controle_interne`, `credit_committee`.
- **Agence non renseignée** : aucun droit (pas de `NULL == NULL`).
- **Direction** : `query.filter(false())` sur les fiches et dossiers.
- **Admin** : refus explicite `administrateur_sans_acces_au_contenu`.

---

## 3. Matrice actions × rôles

Légende : **O** autorisé, **—** refusé, **P** partiel ou conditionné,
**L** lecture seule.

| Action | analyst | supervisor | pme_director | credit_committee | back_office | compliance | risques | controle_int. | auditor | direction | admin |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Se connecter | O | O | O | O | O | O | O | O | O | O | O |
| Créer / modifier un client | O | — | — | — | — | — | — | — | — | — | — |
| Créer un dossier | O | — | — | — | — | — | — | — | — | — | — |
| Déposer une pièce | O | — | — | — | — | — | — | — | — | — | — |
| Lancer l'analyse | O | — | — | — | — | — | — | — | — | — | — |
| Demander une dérogation | O | O | O | O | — | — | O | — | — | — | — |
| Approuver une dérogation | — | O | — | O | — | — | O | — | — | — | — |
| Décider un dossier | — | O | — | O | — | — | — | — | — | — | — |
| Décider un dossier PME (seconde validation) | — | — | P | O | — | — | — | — | — | — | — |
| Saisir le suivi de remboursement | — | O | — | — | O | — | — | — | — | — | — |
| Créer une version de règle | — | — | — | — | — | — | O | — | — | — | — |
| Approuver une version de règle | — | O | — | O | — | — | O | — | — | — | — |
| Consulter les règles | O | O | O | O | O | O | O | O | O | O | O |
| Exporter un dossier (DSAR) | — | — | — | — | — | O | — | — | O | — | — |
| Consulter la qualité des données | O | O | O | O | — | O | O | O | O | O | O |
| Exporter les états mensuels | O | O | O | O | — | O | O | O | O | O | O |
| Tableau de bord analyste | O | — | — | — | — | — | — | — | — | — | O |
| Tableau de bord superviseur | — | O | — | — | — | — | — | — | — | — | O |
| Tableau de bord risques | — | — | — | — | — | — | O | O | O | — | O |
| Tableau de bord direction | — | — | — | — | — | — | — | — | — | O | O |
| Tableau de bord audit | — | — | — | — | — | — | — | O | O | — | O |
| Gérer les comptes | — | — | — | — | — | — | — | — | — | — | O |
| Lire le journal d'audit | — | — | — | — | — | O | O | O | O | — | — |
| Révoquer ses sessions | O | O | O | O | O | O | O | O | O | O | O |

**Notes** :

- `admin` est refusé à la création d'une version de règle (test dédié).
- Les rôles `risques`, `controle_interne`, `auditor` et `direction` sont en
  **lecture seule** : `POST /reporting/_guard/mutation-check` renvoie 403.
- `back_office` n'a pas accès aux rapports (choix de conception, à valider).
- Les rôles français (`analyste`, `directeur_agence`, `direction_regionale`,
  `risk_manager`) existent dans les listes de dérogations ou d'approbation mais
  **ne sont pas acceptés à la création d'un compte**. Écart à harmoniser.

---

## 4. Contrôles de séparation des tâches

| Contrôle | Règle | Preuve |
|---|---|---|
| Décision de son propre dossier | Interdite au saisisseur et à l'instructeur | `ensure_decision_perimeter` |
| Dérogation | Demandeur ≠ approbateur | `derogations.py` |
| Version de règle | Auteur ≠ approbateur | `rule_versioning.py` |
| Administration / décision | `admin` ne décide jamais | `admin` exclu de `DECISION_ROLES` |
| Personne concernée | Ne décide pas son propre dossier | Contrôle sur l'e-mail de la personne liée |
| Membre du comité | Ne décide pas un dossier qu'il a saisi | Contrôle par `submitted_by` |

---

## 5. Double authentification

| Rôle | MFA exigée |
|---|---|
| `admin` | Oui |
| `supervisor` | Oui |
| `pme_director` | Oui |
| `credit_committee` | Oui |
| `compliance_officer` | Oui |
| `analyst`, `back_office`, `auditor`, `risques`, `controle_interne`, `direction` | Non par défaut |

Variable : `MFA_REQUIRED_ROLES`. Recommandation : étendre à `risques` et
`auditor` avant la production.

---

## 6. Paramétrage

| Variable | Valeur par défaut | Effet |
|---|---|---|
| `DECISION_ROLES` | `supervisor,credit_committee` | Qui décide |
| `REPAYMENT_UPDATE_ROLES` | `back_office,supervisor` | Qui met à jour le remboursement |
| `RELATED_PARTY_ACCESS_ROLES` | `compliance_officer,auditor,controle_interne,credit_committee` | Qui voit les personnes liées |
| `DSAR_EXPORT_ROLES` | `compliance_officer,auditor` | Qui exporte les données personnelles |
| `MFA_REQUIRED_ROLES` | 5 rôles décisionnaires | Qui doit utiliser TOTP |
| `SEPARATION_OF_DUTIES_ENABLED` | `true` | Active les contrôles |
| `DECISION_REQUIRE_SAME_AGENCY` | `true` | Décision dans l'agence |

Ces valeurs sont des **hypothèses de conception**, pas des règles bancaires.
Elles doivent être validées par la banque et figées dans sa politique.

---

## 7. Refus et journalisation

Chaque refus d'accès écrit une ligne :

```
ACCES_REFUSE user_id=... role=... agency=... resource=... resource_id=...
             reason=... request_id=...
```

Motifs normalisés : `hors_portefeuille`, `hors_agence`,
`administrateur_sans_acces_au_contenu`, `direction_agregats_uniquement`,
`role_lecture_seule`, `role_non_decisionnaire`, `saisisseur`, `instructeur`,
`personne_conceree`, `personne_liee_hors_groupe`.

---

## 8. Points à trancher par la banque

1. La grille de délégation par montant (aujourd'hui : rôle seulement).
2. Le périmètre exact du superviseur : agence ou portefeuille.
3. L'accès du back-office aux rapports.
4. La MFA pour les rôles risques et audit.
5. L'usage des libellés de rôles français.
6. La durée de conservation des journaux de refus.
