# Checklist de pilote

Date : 27 novembre 2026.
Objet : ce qui doit être vrai **avant** de faire tourner l'outil sur des dossiers
réels, en environnement bancaire. Chaque ligne indique un état vérifiable, pas une
intention.

États utilisés : **Fait** (prouvé dans le dépôt), **Partiel** (existe mais
incomplet), **À faire** (n'existe pas).

---

## 1. Socle technique

| Élément | État | Preuve / remarque |
|---|---|---|
| Schéma recréable depuis le dépôt | **Fait** | Chaîne Alembic unique, `alembic current` = `0012_legacy_convergence (head)`, `alembic check` vert avec `postgres` et `creditrisk_app`. |
| Suite de tests verte | **Fait** | Dernière exécution complète : 315 tests, sortie 0 (`logs/pytest_final.log`). |
| Build frontend | **Fait** | `npm run build` sortie 0 ; `npm run lint` sortie 0, 1 avertissement préexistant (`AuthContext.tsx`). |
| Base de démonstration chargée | **Partiel** | `scripts/load_test_seed.py` et `scripts/apply_seed.py` existent ; le jeu de recette exposé par `/dashboard` compte 10 entrées synthétiques. |
| Sauvegarde et restauration testées | **Fait** | `scripts/backup.sh` / `restore.sh` ; restauration mesurée sur 50 000 clients et 50 000 dossiers. |
| Chiffrement des sauvegardes | **À faire** | Non pris en charge par le script ; dépend du stockage de destination. |
| Supervision (métriques, alertes) | **À faire** | Sondes `/health/live` et `/health/ready` seulement. |

## 2. Sécurité

| Élément | État | Preuve / remarque |
|---|---|---|
| Contrôle d'accès par dossier et par agence | **Fait** | `app/auth/access.py`, tests `TestPerFileAccessControl`, cloisonnement LOT 3A. |
| Séparation des tâches à la décision | **Fait** | Ni saisisseur ni instructeur ne décident ; `admin` exclu. |
| MFA sur les rôles privilégiés | **Fait** | 5 rôles par défaut ; défi MFA non utilisable comme session. |
| SSO annuaire réel | **À faire** | Mode démonstration uniquement (`/auth/sso/demo/*`). |
| Expiration d'inactivité | **Fait** | 15 minutes, testé à 16 minutes. |
| Journal d'audit chaîné | **Fait** | Détection d'altération testée. |
| Journal d'audit **non modifiable** | **À faire** | Déclencheurs et `REVOKE` non appliqués (`audit_immutabilite.md`). |
| Gestion des secrets | **Partiel** | `.env.example` fourni, secrets hors dépôt ; `rotation_secrets.md` existe. Rotation non automatisée. |
| Scan de secrets | **Partiel** | Configuration `.gitleaks.toml` et tâche CI ; dernier scan non rejoué. |
| Test d'intrusion | **À faire** | — |

## 3. Conformité et données personnelles

| Élément | État | Preuve / remarque |
|---|---|---|
| Registre des traitements | **Fait** | `documentation/exploitation/registre_traitements.md`, généré par script. |
| Modèle de déclaration ARTCI | **Fait (modèle)** | `modele_declaration_donnees.md` — à compléter par la banque. |
| Récépissé / autorisation ARTCI | **À faire** | La banque est déclarante. |
| Information du client et consentement | **Partiel** | Champs présents et exportables ; aucun canal de recueil probant. |
| Notification de décision sous 48 h | **Partiel** | Trace du déclenchement écrite et chaînée ; aucun envoi réel. |
| Droit d'accès / export de dossier | **Fait** | `GET /customers/{id}/export`, réservé à la conformité et à l'audit, journalisé. |
| Transfert hors Côte d'Ivoire (modèle externe) | **À faire** | `AI_ENABLED=false` par défaut ; autorisation préalable non obtenue. |
| Politique de conservation validée | **À faire** | Durées 10/5/3 ans codées, non vérifiées. |

## 4. Métier et gouvernance

| Élément | État | Preuve / remarque |
|---|---|---|
| Référentiel de seuils versionné et approuvable | **Fait (mécanisme)** | `/lot2c/versions`, approbation par un autre rôle ; aucune version initiale n'est encore approuvée formellement. |
| Version initiale approuvée par le comité | **À faire** | Décision de la banque. |
| Dérogations plafonnées et tracées | **Fait** | 10 points, motif ≥ 20 caractères, demandeur ≠ approbateur, usure bloquante. |
| Plafonds de délégation validés | **Partiel** | Contrôle codé ; valeurs de travail à confirmer. |
| Codes de refus arrêtés | **Partiel** | `R01`–`R14` fermés dans le code ; nomenclature à confirmer. |
| Suivi de remboursement avec source et auteur | **Partiel** | Rôles `back_office`/`supervisor` ; pas de pièce justificative obligatoire. |
| Analyse financière des entreprises | **À faire** | Données saisies, aucun ratio ni notation (P2-8). |
| Seuils et définitions validés par le risque | **À faire** | Voir `registre_risques_residuels.md`, R3. |

## 5. Exploitation et interfaces

| Élément | État | Preuve / remarque |
|---|---|---|
| Déploiement sur l'infrastructure cible | **À faire** | Vérifié localement seulement. |
| Procédure de retour arrière | **Fait** | `documentation/exploitation/deploiement.md`. |
| Haute disponibilité / répartition de charge | **À faire** | Une seule instance. |
| Limitation de débit au proxy / WAF | **À faire** | — |
| Écrans du bloc F | **Partiel** | Fiche client, rapports, comptes, dérogations compilés ; non parcourus dans un navigateur. |
| Formation des utilisateurs | **À faire** | Aucun support de formation. |

## 6. Décisions à obtenir avant le premier dossier réel

| Qui | Ce qu'il doit décider |
|---|---|
| Comité de crédit | Approbation de la version initiale des règles et désignation de l'approbateur. |
| Risque | Seuils de DTI, reste à vivre, définition du défaut, retrait de la PD. |
| Conformité / juridique | TEG retenu, base légale ARTCI, durées de conservation, transfert éventuel. |
| Contrôle interne | Dérogations, délégations, séparation des tâches en agence à effectif réduit. |
| RSSI | MFA, sessions, annuaire, immuabilité de l'audit, test d'intrusion. |
| DSI | Sauvegardes chiffrées, environnements séparés, supervision. |

## 7. Règle d'arrêt

Le pilote ne doit pas démarrer si l'une des conditions suivantes est fausse :

1. la version initiale des règles est approuvée et traçable ;
2. aucun accès à un dossier hors périmètre n'est possible (analyste, agence) ;
3. le journal d'audit est append-only ou son altération est détectée et ancrée ;
4. les durées de conservation et la base légale sont écrites, pas supposées ;
5. un utilisateur formé sait ce que l'outil ne fait pas (pas de PD, pas de notation).
