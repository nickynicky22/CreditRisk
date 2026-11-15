# Journal du LOT 2 — Calculs et cycle de vie des dossiers (particuliers)

Date : 29 octobre 2026, complété le 30 octobre 2026 après audit de la base réelle,
puis le 1er novembre 2026 après application effective des migrations.
Périmètre validé : **particuliers uniquement** ; personnes morales au lot suivant ;
IA limitée aux indicateurs sur données synthétiques ; hébergement local supposé,
à confirmer avec une banque.

---

## 1. Fichiers créés ou modifiés

### Backend — nouveaux fichiers

| Fichier | Rôle | Raison |
|---|---|---|
| `backend/app/services/teg.py` | TEG actuariel en `Decimal`, échéancier FCFA entiers | LOT 2.A/B. Le calcul était enfoui dans `pricing.py`, avec l'assurance déduite du net et des montants à 2 décimales. Il fallait un objet testable : échéancier, net, taux mensuel, TEG. |
| `backend/app/services/statuses.py` | Statuts canoniques, table des transitions, matrice par rôle, journalisation, fiabilité de l'analyse | LOT 2.E. Aucun statut n'était contrôlé ; `under_review` était écrit directement par le moteur. |
| `backend/app/services/integrity.py` | Déclencheur PostgreSQL `trg_application_status_guard` | LOT 2.E. Un contrôle applicatif seul se contourne par SQL ; le déclencheur rend le contournement impossible. |
| `backend/tests/test_lot2_teg.py` | 29 tests TEG / précision / validation / alignement de la mensualité | LOT 2.A/B/C, dont un cas « frais élevés » sous le plafond et des entrées manquantes/non finies. |
| `backend/tests/test_lot2_identite.py` | 4 tests client unique | LOT 2.D. |
| `backend/tests/test_lot2_etats.py` | 13 tests machine à états et immuabilité | LOT 2.E, dont l'entrée en analyse journalisée, un champ non financier protégé après approbation et le rattachement initial d'agence. |
| `backend/tests/test_lot2_migration.py` | 4 tests de la migration (montée, descente, aller-retour, refus des doublons) | Exigence « migration réversible testée sur une base contenant déjà des dossiers ». Le schéma de test est autonome : il ne dépend plus de l'état de `public`. |
| `backend/scripts/migrations/0002_lot2_teg_identite_etats.sql` | Migration 0002 | Colonnes de frais, statuts, journal, garde-fous, unicité d'identité, droits du rôle applicatif sur les objets créés. |
| `backend/scripts/migrations/0002a_lot2_doublon_identite.sql` | Résolution du doublon d'identité, reproductible | Trace et rejoue la décision prise sur la base de développement (sauvegarde, preuve d'audit, retrait de la seule pièce en conflit sans dossier) avant 0002. |
| `backend/scripts/migrations/0002_lot2_teg_identite_etats_rollback.sql` | Retour arrière | Réversibilité demandée. |
| `backend/scripts/migrations/0004_lot2_doublon_client.sql` | Suppression de la fiche client en double, avec sauvegarde et preuve d'audit | Après 0002a, `CR-2026-000004` subsistait sans pièce mais avec six lignes de profil identiques à `CR-2026-000002`. |
| `backend/scripts/migrations/0004_lot2_doublon_client_rollback.sql` | Restauration exacte de la fiche et de ses lignes filles | Réversibilité : colonnes générées exclues, sauvegarde dans `backup_lot2_20261101`. |
| `backend/scripts/migrations/0005_lot1_agences_donnees_existantes.sql` | Rattachement des données existantes à une agence | `agency = NULL` sur tous les comptes, clients et dossiers : aucun superviseur ne les voyait. |
| `backend/scripts/migrations/0005_lot1_agences_donnees_existantes_rollback.sql` | Retour arrière du rattachement, limité aux lignes reprises | Le journal `agences_reprises` dit exactement ce qui a été changé ; le déclencheur est neutralisé le temps de l'opération (propriétaire uniquement). |
| `backend/scripts/migrate.ps1` | Sauvegarde `pg_dump` puis application ordonnée des migrations, avec vérification finale | Éviter PgAdmin et le copier-coller SQL ; refuse de migrer sans sauvegarde valide. |

### Backend — fichiers modifiés

| Fichier | Modification | Raison |
|---|---|---|
| `app/services/pricing.py` | `compute_pricing` délègue à `teg.compute_teg` ; `PricingResult` porte commissions, autres frais, net, échéancier | Une seule implémentation du TEG ; le contrôle d'usure porte sur le TEG, pas sur le nominal. |
| `app/services/teg.py` | Validation explicite des valeurs manquantes / non finies ; `build_schedule` valide aussi ses entrées | LOT 2.B : une entrée absente ne doit jamais produire un TEG silencieux. |
| `app/services/integrity.py` | Le déclencheur compare les lignes entières (hors statut et `updated_at`) pour un dossier clos ; exception étroite `agency` NULL → valeur | LOT 2.E : l'immuabilité ne se limite plus aux seuls montants, tout en permettant le rattachement initial des dossiers hérités. |
| `app/services/affordability.py` | `insurance_fcfa` réparti sur la durée, inclus dans la mensualité, le DTI et la capacité finançable | La mensualité affichée est l'échéance réelle, identique à celle de l'échéancier du TEG. |
| `app/services/decision_engine.py` | Transmet l'assurance du dossier à la capacité de remboursement | Sans elle, le DTI sous-estime le coût du crédit. |
| `app/models/application.py` | `commission_fcfa`, `other_fees_fcfa`, contrainte `ck_loan_applications_status`, table `application_status_transitions` | Persistance des frais, vocabulaire fermé, journal. |
| `app/models/customer.py` | `document_number_normalized` (colonne générée) + contrainte d'unicité `(document_type, document_number_normalized)` | LOT 2.D : unicité garantie par la base, pas seulement par l'API. |
| `app/models/__init__.py` | Export `ApplicationStatusTransition` | Cohérence des imports. |
| `app/schemas/application.py` | Champs de frais en entrée/sortie, `StatusTransitionIn`, `analysis_reliable` / `reliability_note` | Exposer les frais, permettre les transitions, ne jamais présenter un dossier incomplet comme fiable. |
| `app/routers/loans.py` | Statut initial `brouillon`, transitions journalisées `brouillon → en_analyse` puis `en_analyse → en_revue`, endpoint `POST /loans/{id}/transition`, décision via la machine à états, fiabilité dans les réponses ; le plafond d'usure ne bloque que l'approbation, jamais le refus | LOT 2.E ; aucune écriture directe du statut, même à la création. |
| `app/routers/customers.py` | Conflit 409 structuré (`existing_customer_id`, `existing_customer_number`), recherche sur la colonne normalisée, gestion de la course entre deux créations | LOT 2.D : signaler et rattacher, jamais écraser. |
| `app/routers/dashboard.py` | Taux d'acceptation calculé sur `approuve` | Vocabulaire canonique. |
| `app/services/decision_engine.py` | Ne touche plus au statut ; transmet commissions et autres frais au calcul du TEG, et l'assurance à la capacité de remboursement | Le moteur calcule, l'humain décide, la transition est journalisée. |
| `app/main.py` | `ensure_security_tables` vérifie `to_regclass('login_attempts')` avant tout DDL | Le rôle applicatif n'a pas le droit DDL : l'ancien `CREATE TABLE IF NOT EXISTS` échouait et journalisait à tort une migration manquante à chaque démarrage, même table présente. |
| `scripts/migrations/0001_p0_correctifs.sql` | Droits du rôle applicatif sur `login_attempts` et sa séquence | Table créée après `grants.sql` : sans ce bloc, le verrouillage de connexion échoue en « permission denied » au premier échec d'authentification. |
| `documentation/grants.sql` | `ALTER DEFAULT PRIVILEGES` + rattrapage des objets déjà créés | Les migrations suivantes n'auront plus à répéter les mêmes `GRANT`. |
| `tests/conftest.py` | Installe les garde-fous après `create_all` | Les tests doivent tourner avec les mêmes garanties que la production. |

### Frontend — fichiers modifiés

| Fichier | Modification | Raison |
|---|---|---|
| `src/types/index.ts` | Statuts canoniques, frais, `proposed_taeg_percent`, `analysis_reliable`, `reliability_note`, conflit structuré | Alignement sur l'API. |
| `src/lib/formatters.ts` | `STATUS_LABELS` séparé de `DECISION_LABELS` ; couleurs pour les deux vocabulaires | Le statut du dossier et la recommandation du moteur ne sont plus le même vocabulaire. |
| `src/api/client.ts` | Extraction du message d'un `detail` structuré | Le 409 d'identité doit rester lisible. |
| `src/pages/LoanNewPage.tsx` | Saisie des quatre postes de frais, affichage du TEG et de la fiabilité | Sans ces champs, le contrôle d'usure est faux. |
| `src/pages/LoanDetailPage.tsx` | TEG, détail des frais, bandeau de fiabilité, décision possible seulement en `en_revue` | LOT 2.E et transparence du coût. |
| `src/pages/LoansListPage.tsx` | Filtres et libellés de statut canoniques | Cohérence. |
| `src/pages/DashboardPage.tsx` | « En revue » = `en_revue` + `en_attente_validation` | Cohérence. |
| `src/pages/CustomerNewPage.tsx` | Propose la fiche existante en cas de conflit d'identité | LOT 2.D côté utilisateur. |

---

## 2. Tests — avant / après

### Avant correction (tests LOT 2 écrits d'abord)

```
cd backend
venv/Scripts/python.exe -m pytest tests/test_lot2_teg.py tests/test_lot2_identite.py \
    tests/test_lot2_etats.py tests/test_lot2_migration.py -q
→ 22 failed, 13 passed
```

Échecs représentatifs : colonnes `commission_fcfa` / `other_fees_fcfa` absentes ;
`/loans/{id}/transition` inexistant ; statut initial `under_review` au lieu de
`en_revue` ; conflit d'identité renvoyé en chaîne simple ; migration 0002 absente.

### Après correction

```
cd backend
venv/Scripts/python.exe -m pytest tests/ -p no:warnings
→ 119 tests, 0 échec, 0 erreur (code de sortie 0)

Après application des migrations, ajout des tests de gouvernance du lot suivant
et des tests d'alignement mensualité / assurance :

```
cd backend
venv/Scripts/python.exe -m pytest -p no:warnings
→ 129 tests, 0 échec (code de sortie 0), dont les 4 tests de migration
```
```

Frontend :

```
cd frontend && npm run build     # tsc -b && vite build
→ code de sortie 0
```

### Vérifications indépendantes (LOT 2.C)

Les valeurs attendues ne sont pas recopiées du service. `test_lot2_teg.py`
recalcule l'échéancier en virgule flottante puis résout le TRI mensuel par
**Newton**, alors que le service travaille en `Decimal` et par **dichotomie**.
Comparaison à 0,1 point près sur six cas :

| Cas | Paramètres | TEG obtenu |
|---|---|---|
| Taux nul | 1 200 000 / 12 mois / 0 % | 0,00 % (exact) |
| Frais nuls | 1 000 000 / 12 mois / 12 % | 12,68 % (= (1+0,01)^12 − 1, formule fermée) |
| Assurance | 2 000 000 / 24 mois / 9 % + 24 000 d'assurance | 10,57 % |
| Frais élevés (sous le plafond) | 2 000 000 / 24 mois / 9 % + 60 000 de frais | 12,74 % |
| Durée courte | 500 000 / 3 mois / 8 % + 1 500 de frais | 10,27 % |
| Durée longue | 5 000 000 / 60 mois / 10 % + 75 000 de frais + 120 000 d'assurance | 12,09 % |

Un cas supplémentaire (13 % nominal, 150 000 de frais) est **refusé** : le
plafond de 14 % s'applique au TEG, pas au taux nominal.

---

## 3. Changement de formule — justification

L'ancien calcul déduisait **l'assurance du net** et n'ajoutait rien aux
échéances. Le LOT 2.A impose : net = capital − frais payés à l'origine ;
échéance = amortissement + assurance périodique. C'est ce qui est implémenté,
et c'est couvert par six tests indépendants (taux nul, frais nuls, assurance,
frais élevés sous le plafond, durée courte, durée longue). Aucune autre formule n'a été
touchée : `affordability.py` (DTI, reste à vivre, capacité de remboursement)
est inchangé.

**Conventions à faire valider par la banque** (aucune n'est une vérité
réglementaire) :

1. `TEG = (1 + i)^12 − 1`, `i` taux mensuel ;
2. prime d'assurance répartie à parts égales sur la durée, faute de barème ;
3. frais, commissions et autres frais déduits du net à l'origine ;
4. arrondi au FCFA entier, dernière échéance absorbant l'écart.

---

## 4. Migration 0002

Contenu : colonnes de frais, traduction des statuts, table
`application_status_transitions`, déclencheur (qui exige une ligne de journal
portant le bon `from_status`, le bon `to_status` et la transaction courante),
numéro de pièce normalisé et unicité.

Testée par `tests/test_lot2_migration.py` sur un schéma pré-0002 **explicite**
(vocabulaire de statut précédent, colonnes de 0001 déjà présentes, aucune colonne
ni table de 0002), peuplé de **trois dossiers existants** (`approved` ×2,
`declined` ×1). Le test ne dépend plus de l'état de `public` : appliquer 0002 à
la base de développement ne le fera plus échouer.

* montée : les trois dossiers passent en `approuve` / `refuse`, aucune perte ;
* descente : retour à `approved` / `declined`, suppression de `commission_fcfa`
  et `other_fees_fcfa` uniquement ; `fees_fcfa`, `insurance_fcfa` et
  `proposed_taeg_percent` restent (ils appartiennent à 0001, prérequis de 0002) ;
* aller-retour montée → descente → montée : rejouable ;
* doublon de pièce : la migration **échoue** et ne laisse aucune modification
  partielle (transaction).

Vérification complémentaire sur une **copie du schéma réel** (3 dossiers,
4 pièces d'identité, statuts `approved` ×2 / `declined` ×1) :

* telle quelle, la migration refuse le doublon historique et ne laisse aucune
  colonne ajoutée ;
* après retrait, **dans le clone uniquement**, de la pièce du doublon qui ne
  porte aucun dossier, la montée traduit les statuts, ajoute les colonnes, la
table de journal et le déclencheur ; la descente restaure `approved` /
  `declined` et conserve les 3 dossiers (4 400 000 FCFA).

```bash
# Prérequis : 0002a (doublon), puis 0001, 0002, 0003 — en tant que propriétaire.
# 0002a était nécessaire sur cette base ; sur une base sans doublon, il ne fait rien.
psql -U postgres -d creditrisk_ai -f backend/scripts/migrations/0002a_lot2_doublon_identite.sql
psql -U postgres -d creditrisk_ai -f backend/scripts/migrations/0001_p0_correctifs.sql
psql -U postgres -d creditrisk_ai -f backend/scripts/migrations/0002_lot2_teg_identite_etats.sql
psql -U postgres -d creditrisk_ai -f backend/scripts/migrations/0003_lot1_perimetres.sql
# retour arrière de 0002
psql -U postgres -d creditrisk_ai -f backend/scripts/migrations/0002_lot2_teg_identite_etats_rollback.sql
```

Avertissements :

* en cas de doublon d'identité, la migration s'arrête et nomme le numéro
  concerné : la fusion de fiches est une décision métier, pas une opération SQL ;
* le retour arrière est **lossy** : `approuve` redevient `approved`, les
  conditions restant dans `credit_decisions.conditions` ; `en_attente_validation`
  redevient `manual_review` ;
* `fees_fcfa`, `insurance_fcfa` et `proposed_taeg_percent` appartiennent à la
  migration 0001 et ne sont pas retirés par le retour arrière de 0002 (le code
  applicatif en a besoin).

---

## 5. Application effective des migrations sur la base de développement

Exécutée le 30 octobre 2026 en tant que propriétaire de la base (`postgres`),
depuis PgAdmin, dans cet ordre : `0002a` (doublon d'identité) → `0001` → `0002`
→ `0003`.

1. **Sauvegarde préalable** : schéma `backup_lot2_20261030` (copie de `users`,
   `customers`, `customer_identification`, `loan_applications`, `audit_logs`)
   créé avant toute modification. Il n'est lisible que par le propriétaire :
   le rôle applicatif n'a aucun droit dessus, une restauration se fait donc avec
   le compte `postgres`.
2. **Doublon d'identité tranché** : la pièce non vérifiée de `CR-2026-000004`
   (aucun dossier) a été retirée ; la preuve complète de la ligne supprimée est
   dans `audit_logs` (id 12, action `DELETE`, motif et numéro de client).
   `CR-2026-000002` conserve sa pièce vérifiée et son dossier approuvé.
3. **Traduction des statuts** : `approved` ×2 → `approuve` ×2 ; `declined` ×1 →
   `refuse` ×1. Total des montants inchangé : 4 400 000 FCFA sur 3 dossiers.
4. **Objets créés** : `login_attempts`, `fees_fcfa`, `insurance_fcfa`,
   `commission_fcfa`, `other_fees_fcfa`, `proposed_taeg_percent`,
   `document_number_normalized` (générée),
   `application_status_transitions`, contrainte `ck_loan_applications_status`,
   index unique `uq_identification_document`, déclencheur
   `trg_application_status_guard`, colonnes `agency` sur `users`, `customers` et
   `loan_applications`.
5. **Droits manquants corrigés** : `creditrisk_app` n'avait aucun droit sur les
   deux tables créées après `documentation/grants.sql`. Rattrapage exécuté par
   le propriétaire (`SELECT/INSERT/UPDATE/DELETE` sur les tables, `USAGE/SELECT`
   sur leurs séquences) et `ALTER DEFAULT PRIVILEGES` ajouté à `grants.sql` ;
   les migrations 0001 et 0002 portent désormais le même bloc, pour que les
   prochaines installations ne dépendent pas d'une étape manuelle.
6. **Essai réel après migration** : API démarrée sur `creditrisk_ai` —
   `GET /health` → 200, démarrage sans erreur ; deux échecs d'authentification
   (`adminbanque@gmail.com` et un compte inconnu) → 401 et **deux lignes
   écrites dans `login_attempts`**, ce qui prouve que le verrouillage de compte
   fonctionne sur la base migrée. Vérifié aussi hors API : insertion et
   suppression dans `login_attempts` et dans `application_status_transitions`
   avec le rôle applicatif, puis annulation de la transaction de test.
7. **Aucun doublon d'identité résiduel** (contrôle `GROUP BY … HAVING count(*)
   > 1` vide) ; `document_number_normalized` renseignée sur les 3 pièces.
8. **Fiche en double supprimée** (migration 0004) : `CR-2026-000004` n'avait
   aucun dossier mais six lignes de profil, identiques à celles de
   `CR-2026-000002` à des espaces près. Sauvegarde dans
   `backup_lot2_20261101` (7 tables), preuve `DELETE` dans `audit_logs`
   (id 15), puis suppression des six lignes filles et de la fiche. Le retour
   arrière a été rejoué dans une transaction annulée : effectifs et fiche
   restaurés à l'identique, puis transaction annulée. État final : 3 clients,
   3 pièces, 3 dossiers.
9. **Agences rattachées** (migration 0005) : `users`, `customers` et
   `loan_applications` portaient `agency = NULL`. La valeur provisoire
   « Agence d'Abidjan » a été posée (1 compte, 3 clients, 3 dossiers), avec la
   liste exacte des lignes reprises dans
   `backup_lot2_20261101.agences_reprises`. La banque doit remplacer cette
   valeur par l'agence réelle de chaque dossier.
   Pour permettre ce rattachement sur des dossiers **clos**, le déclencheur
   `trg_application_status_guard` accepte désormais une seule exception : le
   passage `NULL → valeur` de `agency`. Déplacer un dossier déjà rattaché reste
   refusé, vérifié sur la base réelle (`UPDATE … agency='Autre agence'` →
   `CheckViolation`) comme par deux nouveaux tests.
10. **Mensualité et échéancier alignés** : `calculate_affordability` accepte
    `insurance_fcfa` et répartit la prime sur la durée, comme
    `teg.build_schedule`. Le DTI, la marge de sécurité et le montant finançable
    portent donc sur l'échéance réellement payée ; le plafond finançable est
    diminué de la part d'assurance. Deux tests vérifient l'égalité à 1 FCFA
    près et la baisse du montant finançable.
11. **Exécuteur de migrations** : `backend/scripts/migrate.ps1` sauvegarde la
    base (`pg_dump`, format personnalisé), refuse de migrer si la sauvegarde
    manque ou est vide, applique les fichiers dans l'ordre et vérifie le
    schéma. Mode `-DryRun` validé ; l'échec sans mot de passe est propre (code
    de sortie 1, message explicite). L'exécution complète demande le mot de
    passe `postgres`, que je n'ai pas : voir §7.

## 6. Ce qui reste à décider / à faire

1. **Valeur d'agence provisoire** : « Agence d'Abidjan » a été posée sur les
   données existantes. La banque doit la remplacer par l'agence réelle de chaque
   dossier ; c'est une donnée d'exploitation, pas un choix technique.
2. Faire valider par la conformité la convention de TEG (annualisation
   actuarielle, répartition de l'assurance, frais déduits du net).
3. **Barème d'assurance** : l'assurance est répartie à parts égales sur la durée
   (convention du TEG, reprise par la capacité de remboursement). Un barème par
   âge ou par capital restant dû changerait les mensualités.

## 7. Ce qui n'a pas pu être vérifié

1. **Aucun essai dans un navigateur** : interface vérifiée par compilation
   TypeScript et par les contrats d'API, pas par un parcours visuel. Le build
   frontend (`npm run build`) passe (code de sortie 0).
2. **Dossier réel de bout en bout non rejoué** : les tests couvrent l'API, mais
   aucune saisie manuelle n'a été faite avec des frais réels. Les essais réels
   portent sur le démarrage, `/health`, l'authentification et les garde-fous SQL.
3. **Connexion réussie non rejouée** : le mot de passe du seul compte existant
   n'est pas connu ; seuls des échecs d'authentification ont été exécutés. Le
   parcours complet connexion → saisie → transition → décision reste couvert par
   les tests, pas par un essai manuel sur `creditrisk_ai`.
4. **Convention TEG non validée par la conformité** : le calcul est cohérent et
   testé, il n'est pas encore « la » méthode de la banque.
5. **`migrate.ps1` non exécuté de bout en bout** : sans le mot de passe
   `postgres`, seuls le mode `-DryRun`, la découverte des outils, la requête de
   vérification et le chemin d'échec ont été exercés. Le premier lancement réel
   demandera ce mot de passe ; la sauvegarde est faite avant toute écriture.
6. **Retours arrière de données non rejoués sur la base réelle** :
   `0004_..._rollback.sql` a été validé dans une transaction annulée (restauration
   identique), `0005_..._rollback.sql` exige le propriétaire pour neutraliser le
   déclencheur et n'a pas été exécuté.
7. **Délégation de pouvoirs** : la machine à états distingue les rôles, mais
   aucun plafond de délégation par montant n'est implémenté.
8. **Concurrence** : les transitions sont protégées par verrou de ligne et par le
   déclencheur, mais aucun test de charge n'a été exécuté.
9. **Retour arrière de schéma (0002) non rejoué sur `creditrisk_ai`** : il est
   testé sur schéma isolé et sur une copie du schéma réel, pas sur la base de
   développement ; y revenir demanderait de refaire les traductions de statut
   (`approuve` → `approved`) et laisserait les colonnes de 0001 en place.
