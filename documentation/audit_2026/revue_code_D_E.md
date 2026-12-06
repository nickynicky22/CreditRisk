# Revue de code — changements D et E

Date : 20 novembre 2026.

Périmètre : suppression des scripts SQL 0006–0008, révision Alembic 0011,
implémentation E (notification client, délais, personnes liées, export,
registre). La revue porte sur le diff non commité et sur les tests exécutés.

## 1. Constats corrigés

| # | Sévérité | Fichier | Constat | Correctif |
|---|---|---|---|---|
| 1 | Haute | `backend/app/routers/loans.py` | `DELAI_DEPASSE` était réécrit à chaque consultation et à chaque transition, gonflant le journal chaîné. | Vérification d'une entrée existante pour le dossier avant écriture ; test `test_alerte_delai_non_dupliquee`. |
| 2 | Haute | `backend/app/auth/access.py` | Une fiche `is_related_party` était refusée en consultation directe (403) mais restait visible dans les listes de clients et de dossiers pour un rôle non habilité. | Filtre SQL dans `scope_customers` et `scope_applications` ; test `test_personne_liee_absente_des_listes`. |
| 3 | Moyenne | `backend/app/routers/loans.py` | Le changement de statut était commité avant l'écriture de `CLIENT_NOTIFICATION` : un échec de notification laissait un statut sans trace. | Les deux écritures sont dans la même transaction ; un seul `commit()` final. |
| 4 | Moyenne | `backend/app/services/processing_register.py` | Le registre affirmait « aucun transfert » alors que `AI_MODE=gemini` peut envoyer des éléments à un fournisseur cloud. | Mention explicite du mode gemini, désactivé par défaut et réservé aux données synthétiques ; traitement IA ajouté au registre. |
| 5 | Basse | `backend/app/services/lot2c_governance.py` | `trace_notification` n'était appelé nulle part et utilisait `datetime.utcnow()` (naïf). | Méthode morte retirée ; la trace réelle est écrite par `client_notifications.py`. |

## 2. Points acceptés ou limites

- **Jours ouvrés vs calendaires** : `verifier_delai_traitement` compte des
  jours calendaires alors que le libellé parle de « jours ouvrés ». Le calcul
  n'a pas été changé : il faudrait un calendrier de jours fériés validé par la
  banque. Le libellé doit être corrigé ou le calcul remplacé avant production.
- **Réclamations** : `suivre_statut_reclamations` reste un point d'extension
  non exposé ; aucune table de réclamation n'existe. Ce n'est pas un suivi
  opérationnel.
- **Auto-décision** : l'identification de la personne concernée repose sur
  l'égalité d'email. C'est une hypothèse, pas un identifiant légal.
- **Rôles** : les groupes `RELATED_PARTY_ACCESS_ROLES` et `DSAR_EXPORT_ROLES`
  sont des hypothèses à valider par la banque.
- **Convergence réelle** : la révision 0012 a été appliquée avec le rôle
  propriétaire (`postgres`) via un `pgpass` local hors dépôt. `alembic check`
  est vert avec `postgres` et avec `creditrisk_app`. Le compte applicatif reste
  sans droit DDL ; aucun mot de passe n'est stocké dans le dépôt.
- **gitleaks** : non rejoué (binaire absent, démon Docker arrêté).

## 3. Vérifications exécutées

| Commande | Résultat |
|---|---|
| `pytest tests/test_lot2e_complements.py tests/test_p2_migration_chain.py tests/test_lots_2c_2d_4b.py -q` | **22 réussis, 0 échec** |
| Chaîne Alembic sur schéma jetable (incluse ci-dessus) | **5 réussis** : une tête 0012, 76 tables, zéro écart, objets 0006–0008 couverts |
| Suite complète après application de 0012 (`AI_MODE=disabled`) | **315 tests, sortie 0** |
| `alembic check` sur la base réelle | **vert** avec `postgres` et `creditrisk_app` : « No new upgrade operations detected. » |

## 4. Verdict

Aucun défaut bloquant n'a été trouvé dans le calcul du TEG ni dans le moteur de
décision : les changements D/E ne touchent pas ces formules. Les deux défauts
fonctionnels trouvés (alerte dupliquée, fuite de listes) sont corrigés et
couverts par des tests. La convergence de la base réelle reste la seule action
non terminée, pour une raison de privilège et non de code.
