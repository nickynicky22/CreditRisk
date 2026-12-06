# Journal du bloc F — Interface

Date : 27 novembre 2026.
Périmètre : écrans manquants de l'interface, construits **sans réécrire
l'application** et sans ajouter d'endpoint côté API. Stress, MFA à la connexion et
tableaux de bord par profil existaient déjà et n'ont pas été refaits.

Aucune formule financière n'a été modifiée. Aucun endpoint backend n'a été créé.

---

## 1. Fichiers créés

| Fichier | Rôle |
|---|---|
| `frontend/src/pages/CustomerDetailPage.tsx` | Fiche client : identité, conformité, connaissance client, pièces, export |
| `frontend/src/pages/AdminUsersPage.tsx` | Liste paginée des comptes, création d'un compte |
| `frontend/src/pages/ReportsPage.tsx` | Qualité des données, états mensuels, exports XLSX et PDF |
| `frontend/src/components/DerogationsPanel.tsx` | Demande et approbation de dérogations dans le dossier |
| `frontend/src/api/users.ts` | `GET/POST /users` |
| `frontend/src/api/governance.ts` | `POST/GET /lot2c/derogations`, approbation |

## 2. Fichiers modifiés

| Fichier | Modification |
|---|---|
| `frontend/src/types/index.ts` | `CustomerDetail`, `DocumentAttachment` |
| `frontend/src/api/customers.ts` | `getCustomer` typé, `listCustomerDocuments`, `uploadCustomerDocument`, `exportCustomer` |
| `frontend/src/api/reporting.ts` | Base des exports corrigée : `VITE_API_URL` → `API_BASE_URL` |
| `frontend/src/App.tsx` | Routes `/customers/:id`, `/reports`, `/admin/users` |
| `frontend/src/components/Layout.tsx` | Navigation : « Rapports » masqué pour `back_office`, « Comptes » réservé à `admin` |
| `frontend/src/pages/CustomersListPage.tsx` | Lien vers la fiche client |
| `frontend/src/pages/LoanDetailPage.tsx` | Panneau de dérogations après les scénarios de stress |

## 3. Comportement obtenu

- **Fiche client** (`/customers/:id`) : identité (personne physique ou morale),
  statut de conformité, statut de connaissance client et sa référence, liste des
  pièces avec type, statut et date d'expiration, formulaire d'upload et export.
- **Pièces** : upload multipart (`file`, `document_type`, `expiry_date` optionnel),
  types `cni`, `passeport`, `titre_sejour`, `justificatif_domicile`,
  `bulletin_salaire`, `releve_bancaire`, `contrat_travail`, `avis_imposition`,
  `photo`, `autre` ; PDF, JPEG et PNG jusqu'à 5 Mo. Le champ `file_path` renvoyé
  par l'API **n'est jamais affiché**.
- **Export client** : bouton visible seulement pour `compliance_officer` et
  `auditor` (rôles de `DSAR_EXPORT_ROLES`) ; le backend applique le contrôle.
- **Comptes** (`/admin/users`) : liste paginée via `X-Total-Count`, création avec
  `email`, `password`, `full_name`, `role`, et `agency` obligatoire pour
  `supervisor` et `back_office`.
- **Rapports** (`/reports`) : qualité des données (indicateurs avec formule,
  période, population), état mensuel du mois choisi, exports XLSX et PDF. La
  navigation masque « Rapports » pour `back_office` ; le backend refuse de toute
  façon ce rôle.
- **Dérogations** : dans le dossier, formulaire de demande (motif écrit, DTI après
  dérogation) et bouton d'approbation pour les rôles approbateurs. Le plafond de
  10 points et l'interdiction d'auto-approbation restent contrôlés par l'API.

## 4. Vérification — exécution réelle du 27 novembre 2026

```bash
cd frontend
npm run build   # tsc -b && vite build → BUILD_EXIT=0
npm run lint    # oxlint → LINT_EXIT=0, 1 warning
```

- Build : 685 modules, `dist/assets/index-h6RnCB5A.js` 761,81 kB (219,85 kB gzip),
  avertissement de chunk > 500 kB — préexistant, non traité dans ce bloc.
- Lint : 0 erreur, **1 avertissement**, `react(only-export-components)` sur
  `src/context/AuthContext.tsx` — préexistant. Les deux avertissements introduits
  par `ReportsPage` et `DerogationsPanel` ont été corrigés (`useCallback`) puis le
  lint a été rejoué.

## 5. Ce qui n'a pas été fait au 27 novembre 2026

- **Aucun parcours dans un navigateur à cette date** : les écrans étaient
  compilés et typés, pas cliqués. La vérification a eu lieu le 6 décembre 2026
  (section 6).
- Aucune capture d'écran, aucun test d'accessibilité.
- Aucun test frontend automatisé : le projet n'a pas de framework de test.
- Pas de découpage du bundle ni de chargement différé.
- Aucun écran pour les versions de règles, les états financiers d'une entreprise,
  les résultats observés ou l'équité.

## 6. Vérification navigateur — 6 décembre 2026

Environnement local : API `uvicorn` sur `127.0.0.1:8000`, frontend Vite sur
`localhost:5173` (seule origine admise par `CORS_ORIGINS`), PostgreSQL local.
Deux comptes synthétiques ont été créés pour la session, puis **désactivés et
leurs sessions révoquées** à la fin : `verif.auditor@local.test` (auditeur,
sans MFA) et `verif.admin@local.test` (administrateur, MFA TOTP).

Parcours réellement effectués dans Chromium :

| Écran | Constaté |
|---|---|
| Connexion auditeur | Formulaire, redirection vers le tableau de bord, session conservée après rechargement |
| Connexion admin | Défi TOTP affiché, code accepté, redirection |
| `/customers` puis `/customers/:id` | Liste des 3 clients, fiche d'Aya Koffi : identité, conformité, connaissance client « À compléter », agence, date, tableau des pièces vide, mention explicite de l'absence de `file_path` |
| Export du dossier (auditeur) | Bouton visible, requête `GET /customers/{id}/export` en **200** après correction |
| `/reports` | Mois `2026-12`, état mensuel et qualité des données rendus ; exports `xlsx` et `pdf` en **200** avec les bons types MIME |
| `/admin/users` | 5 comptes listés avec rôle, agence, MFA et date ; formulaire de création ; champ Agence affiché seulement pour `supervisor` / `back_office` |
| Navigation | « Comptes » visible pour l'admin seulement, « Rapports » visible pour l'auditeur, aucun accès dossier pour l'admin |

Deux défauts bloquants ont été trouvés par ce parcours et corrigés :

1. **Connexion sans session persistée.** La séquence `audit_logs_chain_seq`
   n'existait dans aucune migration (seulement dans le schéma de test). Le
   `nextval` échouait, l'erreur PostgreSQL annulait la transaction, et la
   session créée juste avant était perdue : l'API répondait 200 puis
   `/auth/me` en 401. Migration `0013_audit_chain_sequence` et sonde de chaîne
   enfermée dans un point de sauvegarde (`app/services/audit.py`).
2. **Export client en 500.** L'action `EXPORT_DOSSIER` n'était pas admise par
   `audit_logs_action_check` ; la même annulation de transaction faisait échouer
   l'export. La contrainte est complétée par `0014_audit_action_vocabulary`, qui
   ajoute aussi `ALERT_DEADLINE`, `CLIENT_NOTIFICATION`, `NOTIFY_DECISION` et
   `UPDATE_USER` (actions du bloc E).

Vérifications de support : `alembic current` = `0014_audit_action_vocabulary`,
`alembic check` sans opération détectée, **317 tests backend réussis**.

### Parcours complémentaires du 6 décembre 2026

- **Dépôt d'une pièce** : compte `analyst` synthétique, client créé pour la
  session, fichier PDF minimal de 69 octets chargé dans le formulaire.
  `POST /customers/{id}/documents/upload` répond **201**, le fichier est écrit
  sous un nom UUID dans `backend/storage/documents/{customer_id}/`, et la ligne
  apparaît dans le tableau avec le type `cni`, le statut « Reçu » et
  l'expiration `01 janv. 2030`. Le message « Pièce déposée. Elle reste « Reçu »
  jusqu'à sa vérification. » s'affiche et le bouton se désactive.
- **Création d'un compte** : formulaire admin rempli puis soumis ;
  `POST /users` répond **201**, le compte apparaît en tête de liste (8 comptes),
  le formulaire est vidé et le rôle revient à `analyst`. Une première tentative
  avec `verif.created@local.test` a été refusée en **422** par `EmailStr`
  (domaine réservé `.test`) : le message d'erreur du serveur s'affiche bien dans
  le formulaire. L'adresse `verif.created@example.com` a été acceptée.

Les comptes de test ont été désactivés et leurs sessions révoquées après le
parcours. Le client `CR-2026-000004` et sa pièce restent dans la base de
développement comme données synthétiques.

Non vérifié dans le navigateur : la pagination au-delà d'une page, le panneau de
dérogations (aucun dossier de prêt ouvert), l'affichage mobile et l'accessibilité.
