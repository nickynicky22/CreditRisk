# Journal des modifications — Bloc E (compléments 2C et 2D)

Date : 19 novembre 2026.

Périmètre : notification client, alerte de délai, personnes liées, export pour
demande d'accès, registre des traitements. Aucune formule financière ni calcul
du TEG n'a été modifié.

## 1. Tests avant / après

### Avant implémentation

Commande : `cd backend && ./venv/Scripts/python.exe -m pytest tests/test_lot2e_complements.py tests/test_lots_2c_2d_4b.py -q`

Résultat réel : **7 échecs, 8 réussis**.

- `GET /customers/{id}/export` → **404** (endpoint absent) ;
- fiche personne liée → **200** pour un analyste (aucune restriction) ;
- auto-décision → **aucune exception** ;
- alerte de délai → texte `Délai<built-in function max>` (bug de formatage) ;
- notification → `ModuleNotFoundError: app.services.client_notifications` ;
- registre → `ModuleNotFoundError: app.services.processing_register`.

### Après implémentation

Commande identique.
Résultat réel : **15 réussis, 0 échec**.

### Suite complète et archive

| Vérification | Résultat réel |
|---|---|
| Suite complète avec `AI_MODE=disabled` | **313 tests collectés, sortie 0** |
| Suite complète sans `AI_MODE` | **313 tests collectés, sortie 0** |
| Suite complète après revue (20 nov.) | **315 tests, sortie 0** |
| Suite complète après application de 0012 | **315 tests, sortie 0** |
| Archive propre (`build_clean_archive.py --check`) | **248 fichiers, aucune entrée interdite** |
| Build frontend (`npm run build`) | **sortie 0** |

## 2. Fichiers créés

| Fichier | Rôle |
|---|---|
| `backend/app/services/client_notifications.py` | Écrit une entrée `CLIENT_NOTIFICATION` chaînée (type, contenu, horodatage, délai 48 h) |
| `backend/app/services/customer_export.py` | Export JSON complet d'une personne (identité, adresses, revenus, dossiers, décisions, pièces sans chemin de stockage) |
| `backend/app/services/processing_register.py` | Registre des traitements en Markdown, avec hypothèses explicites |
| `backend/scripts/generate_processing_register.py` | Génère `documentation/exploitation/registre_traitements.md` |
| `backend/tests/test_lot2e_complements.py` | 5 tests d'intégration et 2 tests de service |
| `documentation/exploitation/registre_traitements.md` | Registre généré |
| `documentation/audit_2026/journal_bloc_E.md` | Ce journal |

## 3. Fichiers modifiés

| Fichier | Modification |
|---|---|
| `backend/app/config.py` | `RELATED_PARTY_ACCESS_ROLES` (défaut : conformité, audit, contrôle interne, comité) et `DSAR_EXPORT_ROLES` (conformité, audit) |
| `backend/app/services/lot2c_governance.py` | `PersonnesLiees` réellement implémenté ; correction du libellé de délai (`max` → valeur) |
| `backend/app/auth/access.py` | Restriction des fiches liées à la consultation et à la décision ; refus d'auto-décision par correspondance email |
| `backend/app/routers/customers.py` | `GET /customers/{id}/export`, journalisé, sans pièce d'identité dans l'audit |
| `backend/app/routers/loans.py` | Notification persistée après changement de statut ; alerte de délai à la consultation et au changement de statut |
| `backend/tests/test_lots_2c_2d_4b.py` | 3 tests de couverture 2C : plafonds de délégation, codes de refus |

## 4. Comportement obtenu

- **Notification** : chaque changement de statut écrit une entrée d'audit
  `CLIENT_NOTIFICATION` avec le type, le contenu, l'horodatage et la mention
  « sous 48 heures ». Le canal d'envoi réel (courrier, SMS, email) reste une
  action d'exploitation : l'application conserve la **preuve du déclenchement**,
  pas la preuve de réception.
- **Délai** : le contrôle est évalué à la consultation et au changement de
  statut ; un dépassement écrit `DELAI_DEPASSE` avec le segment, le nombre de
  jours et le maximum. L'alerte n'est écrite qu'une fois par dossier : une
  consultation répétée ne réécrit pas `DELAI_DEPASSE`. Les valeurs 5 jours
  (particulier) et 20 jours (PME) restent celles du code métier existant ;
  elles sont à valider par la banque.
- **Personnes liées** : une fiche `is_related_party` n'est consultable que par
  les rôles configurés. Un analyste hors groupe reçoit `403`. La personne
  concernée (même email que la fiche) ne peut pas décider son dossier.
- **Export** : `GET /customers/{id}/export` est réservé aux rôles d'export,
  journalisé `EXPORT_DOSSIER`, et ne recopie ni pièce d'identité ni chemin de
  stockage dans le journal.
- **Registre** : document Markdown avec finalités, catégories, durées,
  destinataires et transferts, chaque élément non vérifié étant étiqueté
  « hypothèse à valider par la banque ».

## 5. Hypothèses à valider

- Le groupe autorisé pour les personnes liées est
  `compliance_officer, auditor, controle_interne, credit_committee`. Le
  superviseur d'agence n'y figure pas : un dossier lié est traité au niveau
  comité. Cette répartition est une hypothèse de conception.
- L'identification de la « personne concernée » se fait par égalité d'email
  entre le compte utilisateur et la fiche client. Ce n'est pas un identifiant
  légal ; à remplacer par un lien explicite (identifiant personne) si la banque
  en dispose.
- L'export est réservé à la conformité et à l'audit. Il contient les données
  d'identité de la personne : il doit être remis selon la procédure de la banque.
- Les durées du registre (5 ans, 10 ans, relation + durée) sont des hypothèses.

## 6. Ce qui n'a pas pu être vérifié

- L'envoi réel de la notification au client (aucun canal SMS/email n'est branché).
- La réception effective dans les 48 heures : seule la trace du déclenchement
  est prouvée.
- L'application des rôles à une organisation réelle (les comptes de test ne
  comprennent pas de `compliance_officer`).
- Le rendu visuel de l'export : aucun écran frontend n'a été ajouté dans ce bloc.
- La CI GitHub, toujours non poussée.
- `gitleaks` : binaire absent et démon Docker arrêté ; le scan n'a pas été rejoué dans ce bloc.
- La convergence `alembic check` de la base réelle : 0012 a été appliquée avec
  `postgres` ; `alembic check` est vert avec `postgres` et `creditrisk_app`.

## 7. Commandes de vérification

```bash
cd backend
./venv/Scripts/python.exe -m pytest tests/test_lot2e_complements.py tests/test_lots_2c_2d_4b.py -q
./venv/Scripts/python.exe -m pytest -q
./venv/Scripts/python.exe scripts/generate_processing_register.py
```

## 8. Revue de code du 20 novembre

Revue détaillée : `documentation/audit_2026/revue_code_D_E.md`.

- `DELAI_DEPASSE` n'est plus réécrit à chaque consultation (test dédié).
- Les fiches personnes liées sont filtrées des listes, pas seulement de la
  consultation directe (test dédié).
- La notification client est commitée avec le changement de statut.
- Le registre mentionne le transfert possible en mode `gemini`.
- `trace_notification`, mort et naïf, a été retiré.

Tests ciblés après correctifs : **22 réussis, 0 échec**. La suite complète sera
relancée après validation de la migration 0012.
