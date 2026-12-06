# Livrable 14 — Plan de tests

**Projet** : CreditRisk AI.
**Date** : 6 décembre 2026.
**Étape couverte** : 2.16.

---

## 1. État actuel

| Élément | Valeur vérifiée |
|---|---|
| Tests backend | **317**, sortie 0 |
| Durée | 196,34 s |
| Fichiers de test | 31 |
| Mode IA | `AI_MODE=disabled` |
| Schéma de test | `creditrisk_test`, isolé de `public` |
| Dernière exécution | 6 décembre 2026 |

Commande :

```bash
cd backend
./venv/Scripts/python.exe -m pytest -q
```

---

## 2. Stratégie

| Niveau | Objet | Outil |
|---|---|---|
| **Unitaire** | Calculs, règles, services | pytest |
| **Intégration** | Services + PostgreSQL réel | pytest + SQLAlchemy |
| **HTTP** | Contrats d'API, codes, permissions | `TestClient` FastAPI |
| **Migration** | Montée, descente, idempotence | Alembic + schéma jetable |
| **Sécurité** | 401/403, verrouillage, MFA, périmètre | pytest |
| **Recette** | Jeu de dossiers et attendus | `/lot4b/recipe/replay` |
| **Non fonctionnel** | Performance, restauration, accessibilité | Manuel / outillage |

### 2.1 Harnais

- Création d'un schéma `creditrisk_test` dédié.
- Copie des seules tables de référence depuis `public`.
- Aucune donnée de développement modifiée.
- Chaque test est isolé par transaction ou nettoyage.
- Les tests ne dépendent pas de l'ordre d'exécution.

**Règle** : un test qui touche `public` ou la base de développement est un
défaut bloquant.

---

## 3. Couverture par domaine

| Fichier | Domaine | Ce qui est vérifié |
|---|---|---|
| `test_p0.py` | Correctifs P0 | Verrouillage, périmètre, séparation, doublons, usure |
| `test_p0_hygiene_archive.py` | Hygiène | Absence de secrets dans l'archive |
| `test_p1_gouvernance.py` | Gouvernance | Versions, approbation, instantané |
| `test_p2_migration_chain.py` | Migrations | Chaîne complète, rejeu |
| `test_lot1_demarrage.py` | Démarrage | Configuration, santé |
| `test_lot1_perimetres.py` | Périmètre | Analyste, agence, global, direction, admin |
| `test_lot1_securite.py` | Sécurité | En-têtes, accès, refus |
| `test_lot2_etats.py` | États | Transitions, statuts |
| `test_lot2_identite.py` | Identité | Pièces, doublons, vérification |
| `test_lot2_migration.py` | Migration | Schéma 0002a → 0005 |
| `test_lot2_teg.py` | TEG | Calcul actuariel, usure |
| `test_lot2b_affordability.py` | Capacité | DTI, PTI, reste à vivre, stress |
| `test_lot2b_eligibilite.py` | Éligibilité | 14 tests aux bornes |
| `test_lot2d_features.py` | Pièces | Upload, formats, taille, statuts |
| `test_lot2e_complements.py` | Compléments | Personnes liées, restrictions |
| `test_lot3a_personnes_morales.py` | PM | Création, champs, parcours |
| `test_lot3b_ratios.py` | Ratios | DSCR, levier, autonomie, BFR |
| `test_lot3c_parcours.py` | Parcours PM | Délégation, rapport |
| `test_lot4_ia.py` | IA | Désactivation, absence de décision |
| `test_lot4b_features.py` | Suivi | Résultats, équité, rejeu |
| `test_lot5_exploitation.py` | Exploitation | Santé, configuration, sauvegarde |
| `test_lot5_migrations.py` | Migrations | Alignement |
| `test_lot5b_auth_audit.py` | Auth / audit | Sessions, MFA, chaîne |
| `test_lot5c_reporting.py` | Reporting | États, exports, agrégats |
| `test_lot_http_endpoints.py` | HTTP | Contrats de bout en bout |
| `test_lots_2c_2d_4b.py` | Lots 2C/2D/4B | Gouvernance, pièces, suivi |
| `test_rule_registry.py` | Référentiel | Synchronisation, versions |
| `test_rule_versions_unique.py` | Unicité | Créations concurrentes |
| `test_users_admin.py` | Comptes | Création, rôles, désactivation |
| `test_documents_reliability.py` | Fiabilité | Pièces obligatoires, expiration |

---

## 4. Traçabilité exigences → tests

| Exigence | Test principal |
|---|---|
| EF-01, EF-02 | `test_lot2_identite`, `test_lot3a_personnes_morales` |
| EF-03 | `test_p0`, `test_lot2_identite` |
| EF-04, EF-05 | `test_lot2d_features`, `test_documents_reliability` |
| EF-07 | `test_lots_2c_2d_4b`, `test_lot_http_endpoints` |
| EF-08 | `test_lot2b_affordability` |
| EF-09 | `test_lot2_teg` |
| EF-10 | `test_p0`, `test_lot2_teg` |
| EF-11 | `test_lot2b_eligibilite` |
| EF-12 | `test_lot3b_ratios` |
| EF-13, EF-14 | `test_p1_gouvernance`, `test_rule_registry` |
| EF-15 | `test_lots_2c_2d_4b` |
| EF-16 | `test_p0`, `test_lots_2c_2d_4b` |
| EF-18 | `test_p0`, `test_lot1_perimetres` |
| EF-19 | `test_lot5b_auth_audit` |
| EF-20 | `test_lot4b_features` |
| EF-21 | `test_lot5c_reporting` |
| EF-22 | `test_users_admin` |
| EF-23 | `test_lot5b_auth_audit` |
| EF-24 | `test_lot_http_endpoints` |

Les exigences EF-06, EF-17 et EF-25 sont **partiellement** couvertes ; EF-17
(délégation par montant) doit être complétée par des tests dédiés.

---

## 5. Recette fonctionnelle

### 5.1 Jeu de recette

| Élément | Valeur |
|---|---|
| Entrées du jeu | 10 |
| Vérification | Correspondance avec une issue valide du moteur |
| Limite | Ne reconstitue pas un dossier complet pour chaque entrée |
| Endpoint | `POST /lot4b/recipe/replay` |

### 5.2 Recette utilisateur (UAT)

| Scénario | Acteur | Résultat attendu |
|---|---|---|
| UAT-01 | Analyste | Créer un client PP complet |
| UAT-02 | Analyste | Déposer 5 pièces, dont une expirée |
| UAT-03 | Analyste | Instruire un dossier et voir les 9 étapes |
| UAT-04 | Analyste | Obtenir un refus expliqué |
| UAT-05 | Analyste | Demander une dérogation |
| UAT-06 | Superviseur | Approuver la dérogation |
| UAT-07 | Comité | Décider un dossier |
| UAT-08 | Comité | Tenter de décider son propre dossier (doit échouer) |
| UAT-09 | Back-office | Saisir un résultat observé |
| UAT-10 | Auditeur | Rejouer une décision de la semaine précédente |
| UAT-11 | Admin | Créer un compte, vérifier l'absence d'accès aux dossiers |
| UAT-12 | Direction | Consulter les agrégats sans nominatif |

Chaque scénario doit être exécuté par une personne qui n'a pas participé au
développement.

### 5.3 Jeu de données

- 20 dossiers fictifs : 10 personnes physiques, 10 personnes morales.
- Cas limites : revenu nul, CDD court, titre expiré, 4 crédits, TAEG au-dessus
  du plafond, pièce expirée, garantie sans expertise.
- Aucune donnée réelle.

---

## 6. Tests non fonctionnels

| Test | Cible | État |
|---|---|---|
| Performance API | 95 % des lectures < 1 s | Non mesuré |
| Charge | 30 utilisateurs, 200 dossiers/mois | Non mesuré |
| Restauration | RPO 24 h, RTO 4 h | Procédure écrite, non testée |
| Accessibilité | Contraste AA, clavier | Non audité |
| Compatibilité | Chrome/Edge, 1 366 px et 1 920 px | Non testé |
| Sécurité | Pentest | Non réalisé |
| Dépendances | `pip-audit`, `npm audit` | Non intégré à la CI |

---

## 7. Critères d'entrée et de sortie

### 7.1 Entrée en recette

- Build déployé sur l'environnement de recette.
- Migrations appliquées.
- Jeu de données fictif chargé.
- Comptes de test créés pour chaque rôle.
- Version de référentiel figée.

### 7.2 Sortie de recette

| Critère | Seuil |
|---|---|
| Tests automatisés | 100 % verts |
| Scénarios UAT | 12/12 réussis |
| Anomalies critiques | 0 ouverte |
| Anomalies majeures | 0 ouverte |
| Anomalies mineures | Documentées et acceptées |
| Couverture des exigences Must | 100 % |
| Test de restauration | Réussi et daté |

---

## 8. Gestion des anomalies

| Sévérité | Définition | Délai |
|---|---|---|
| Critique | Décision fausse, fuite de données, indisponibilité | Immédiat |
| Majeure | Fonction inutilisable, contrôle contourné | 5 jours |
| Mineure | Libellé, ergonomie, cas rare | Version suivante |

Toute anomalie critique doit être accompagnée d'un test de non-régression
avant clôture.

---

## 9. Écarts du plan de test

| Écart | Risque | Action |
|---|---|---|
| Pas de test end-to-end navigateur | Régression d'interface | Ajouter Playwright sur 5 parcours |
| Pas de mesure de couverture | Zones non testées | `pytest-cov`, seuil 70 % |
| Pas de test de charge | Indisponibilité | Test k6 avant pilote |
| Pas d'audit d'accessibilité | Non-conformité | Revue + outil automatisé |
| Pas de pentest | Vulnérabilité | Prestataire avant pilote |
| Pas de test de restitution PDF | Document faux | Comparer 10 PDF à un modèle |
| Pas de test multi-navigateur | Blocage utilisateur | Matrice Chrome/Edge/Firefox |

---

## 10. Calendrier des tests

| Moment | Test |
|---|---|
| À chaque commit | Tests unitaires et HTTP |
| À chaque migration | Chaîne complète montée/descente |
| Avant livraison | Suite complète + recette |
| Avant pilote | UAT, performance, restauration, pentest |
| Pendant le pilote | Non-régression hebdomadaire, suivi des incidents |
| Après pilote | Bilan, mise à jour du plan |
