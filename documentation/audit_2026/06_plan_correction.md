# Mission 6 — Plan de correction priorisé

**Priorités**

| Rang | Signification | Conséquence si non fait |
|---|---|---|
| **P0** | Bloquant : faille de sécurité, non-conformité, décision non défendable | L'outil ne doit pas être montré à une banque |
| **P1** | Avant pilote en environnement réel | Le pilote produira des données inexploitables ou un incident |
| **P2** | Avant mise en production | Refus d'homologation |
| **P3** | Après le pilote | Dette technique qui s'accumule |

**Effort** : en jours-homme, pour un développeur seul qui connaît le code. Ne comprend ni les délais de la banque, ni la validation par des tiers.

---

## P0 — Bloquant

### P0-1 — Verrouillage de connexion · **FAIT**

| | |
|---|---|
| **Problème** | 25 échecs successifs puis connexion réussie : aucune limite de tentatives. |
| **Preuve** | Audit §3 ; reproduit avant correction. |
| **Risque** | Prise de contrôle d'un compte analyste par force brute, accès à tout le portefeuille. |
| **Solution** | 5 échecs → verrouillage 15 min par compte (`429` + `Retry-After`), journalisation de toutes les tentatives, message d'erreur unique, hachage factice pour égaliser le temps de réponse. |
| **Critère d'acceptation** | Le bon mot de passe est **refusé** après 5 échecs ; le message est identique pour compte inconnu / mot de passe faux / compte verrouillé. |
| **Tests** | `TestLoginLockout` — 3 tests, verts. |
| **Effort** | 0,5 j — fait. |
| **Validation humaine** | Responsable sécurité : politique de verrouillage (seuil, durée, procédure de déverrouillage) — **à confirmer par la banque**. |

### P0-2 — Documentation d'API publique · **FAIT**

| | |
|---|---|
| **Problème** | `/docs`, `/redoc`, `/openapi.json` exposés : cartographie complète de l'API pour un attaquant. |
| **Solution** | Désactivés par défaut (`API_DOCS_ENABLED=false`), interdiction en production (démarrage refusé). |
| **Critère d'acceptation** | `/docs` renvoie 404 par défaut ; l'application refuse de démarrer si `APP_ENV=production` et `API_DOCS_ENABLED=true`. |
| **Tests** | Vérification manuelle + configuration. |
| **Effort** | 0,2 j — fait. |

### P0-3 — Contrôle d'accès par dossier · **FAIT**

| | |
|---|---|
| **Problème** | Un analyste lit n'importe quel dossier, télécharge n'importe quel PDF, voit les statistiques globales. |
| **Preuve** | Audit §1 ; corrigé puis testé. |
| **Risque** | Violation du secret bancaire, atteinte à la vie privée, non-conformité loi n°2013-450. |
| **Solution** | Contrôle centralisé (`app/auth/access.py`) : portefeuille personnel pour l'analyste, vision globale pour admin / comité / conformité / audit. Agrégats scopés, avec `scope` explicite dans la réponse. |
| **Critère d'acceptation** | Un analyste reçoit `403` sur le dossier d'un autre, ne le voit pas dans sa liste, et ses statistiques n'incluent que son portefeuille. |
| **Tests** | `TestPerFileAccessControl` — 3 tests, verts. |
| **Effort** | 1 j — fait. |
| **Validation humaine** | Conformité : qui doit voir quoi (le périmètre « portefeuille » est une hypothèse de conception, à valider). |

### P0-4 — Séparation des tâches · **FAIT**

| | |
|---|---|
| **Problème** | Le saisisseur décide son propre dossier. |
| **Solution** | `403` si `application.submitted_by == current_user.id`, **sans dérogation administrateur**. |
| **Critère d'acceptation** | Un analyste ne peut pas décider son dossier ; un membre du comité le peut s'il ne l'a pas saisi. |
| **Tests** | `TestSeparationOfDuties` — 2 tests, verts. |
| **Effort** | 0,3 j — fait. |
| **Validation humaine** | Contrôle interne : la règle est-elle acceptable en cas d'urgence (agence à un seul analyste) ? Si dérogation, elle doit être nommée, motivée et tracée. |

### P0-5 — Doublons clients · **FAIT**

| | |
|---|---|
| **Problème** | Le même client saisi deux fois crée deux fiches ; l'historique se disperse. |
| **Solution** | Refus `409` sur pièce d'identité (PP) ou RCCM (PM), après normalisation ; homonymies non bloquantes. |
| **Critère d'acceptation** | Deuxième saisie avec la même pièce (même écrite autrement) refusée, avec le numéro de la fiche existante. |
| **Tests** | `TestDuplicateCustomer` — 1 test, vert. |
| **Effort** | 0,5 j — fait. |
| **Validation humaine** | Aucune. |

### P0-6 — Plafond d'usure sur le TAEG · **FAIT**

| | |
|---|---|
| **Problème** | Le plafond était testé sur le taux **nominal** ; frais et assurance n'existaient pas. Un crédit à 12 % nominal avec 4 % de frais passait pour conforme alors que son TAEG dépasse 14 %. |
| **Preuve** | Audit §4 ; calcul reproduit : 12 % nominal + 160 000 FCFA de frais/assurance sur 2 M sur 24 mois = **16 % de TAEG**. |
| **Risque** | **Prêt usuraire** : sanction pénale et disciplinaire pour la banque, nullité des intérêts. C'est le risque le plus grave du projet. |
| **Solution** | Champs `fees_fcfa` et `insurance_fcfa` obligatoires ; TAEG actuariel par actualisation des flux ; refus `422` à l'instruction ; refus `409` si le comité tente d'approuver un dossier non conforme, même hérité. |
| **Critère d'acceptation** | Un TAEG de 16 % est refusé ; un TAEG conforme avec frais est accepté ; un dossier marqué non conforme ne peut jamais être approuvé. |
| **Tests** | `TestUsuryOnTaeg` — 3 tests, verts. |
| **Effort** | 1,5 j — fait. |
| **Validation humaine** | Conformité + juridique : **mode de calcul du TEG retenu par la banque** (assurance sur capital initial ou restant dû, frais déduits du net ou payés à part). Le calcul est juste, mais il doit correspondre à la pratique contractuelle de la banque. |

### P0-7 — En-têtes de sécurité HTTP · **FAIT**

| | |
|---|---|
| **Solution** | `X-Content-Type-Options`, `X-Frame-Options: DENY`, `Referrer-Policy`, `COOP`, `Permissions-Policy`, `Cache-Control: no-store`, HSTS en HTTPS ; CORS explicite, `*` interdit en production. |
| **Critère d'acceptation** | En-têtes présents sur toutes les réponses, y compris les erreurs. |
| **Effort** | 0,3 j — fait. |

### P0-8 — Migration non appliquée à la base · **ACTION D'EXPLOITATION**

| | |
|---|---|
| **Problème** | La migration `0001_p0_correctifs.sql` n'a **pas** été appliquée à `creditrisk_ai`. Le compte applicatif n'a pas — volontairement — le droit de créer des objets dans `public`. |
| **Preuve** | `login_attempts` absent, `fees_fcfa`/`insurance_fcfa` absents sur la base réelle ; erreur `InsufficientPrivilege` lors de la tentative. |
| **Risque** | En l'état, la connexion échoue et la création de dossier échoue : l'application n'est pas utilisable. |
| **Solution** | Exécuter la migration avec le propriétaire de la base. |
| **Commande** | `psql -U postgres -d creditrisk_ai -f backend/scripts/migrations/0001_p0_correctifs.sql` |
| **Critère d'acceptation** | `login_attempts` existe et `fees_fcfa`, `insurance_fcfa`, `proposed_taeg_percent` sont présentes ; une connexion aboutit. |
| **Tests** | `TestMigration0001` prouve que le SQL est correct et rejouable (schéma jetable). |
| **Effort** | 0,1 j — **à faire par le propriétaire de la base**. |
| **Validation humaine** | Oui : opération d'administration. |

---

## P1 — Avant pilote en environnement réel

### P1-1 — Le référentiel de seuils n'est pas versionné

| | |
|---|---|
| **Problème** | `decision_rules` permet de modifier un seuil sans version, sans approbateur, sans historique. |
| **Preuve** | Schéma de la table : ni `version`, ni `effective_from`, ni `approved_by`. |
| **Risque** | Impossible de répondre à « pourquoi ce refus en mars ? » ; un audit interne le relèvera immédiatement. |
| **Solution** | Tables `rule_versions` + `rule_set_items`, immuabilité après approbation, snapshot par dossier. |
| **Critère d'acceptation** | Toute décision référence une version approuvée ; un dossier de 2026 reste rejouable après changement de seuil. |
| **Tests** | Rejeu d'un dossier avec l'ancienne version : résultat identique ; tentative de modification d'une version approuvée : refusée. |
| **Effort** | 5–8 j |
| **Validation humaine** | Comité de crédit : approbation de la version initiale, et désignation de l'approbateur. |

### P1-2 — Aucun script de création du schéma dans le dépôt

| | |
|---|---|
| **Problème** | La base existe sur cette machine, mais **le dépôt ne contient pas le DDL**. Un tiers ne peut pas reconstruire l'environnement. |
| **Preuve** | Aucun fichier `.sql` de création de schéma (seuls `grants.sql` et la migration P0 existent). Le README annonce une installation qui n'est pas reproductible. |
| **Risque** | Installation impossible ailleurs, restauration impossible, revue de schéma impossible. C'est un motif de rejet immédiat en revue technique. |
| **Solution** | Générer le DDL complet depuis les modèles, l'exécuter sur une base vierge, le versionner ; adopter Alembic pour la suite. |
| **Critère d'acceptation** | Sur une machine vierge, une seule commande recrée un schéma fonctionnel, et la suite de tests passe. |
| **Tests** | Test d'installation : base vide → schéma → référentiels → 15 tests verts. |
| **Effort** | 2–3 j |
| **Validation humaine** | Aucune. |

### P1-3 — Palier gratuit IA interdit en production · **FAIT**

> **État** : `AI_ENABLED` (défaut `false`) et `AI_PROVIDER_TIER` (`free` par défaut) ajoutés. `validate_ai_configuration()` refuse le démarrage en production si l'IA est activée avec un palier gratuit, ou sans clé d'API. 5 tests (`TestGardeFouIaProduction`).

| | |
|---|---|
| **Problème** | La configuration ne distingue pas un palier gratuit d'un palier payant. |
| **Risque** | Envoi de données de clients à un fournisseur qui se réserve le droit de les réutiliser. Non-conformité directe. |
| **Solution** | Variable explicite (`AI_PROVIDER_TIER=paid` requis en production) ; démarrage refusé sinon ; aucun appel IA si `AI_ENABLED=false` (défaut). |
| **Critère d'acceptation** | `APP_ENV=production` + palier gratuit → refus de démarrer, message explicite. |
| **Tests** | Test de démarrage avec configuration interdite. |
| **Effort** | 0,5 j |
| **Validation humaine** | Conformité : décision d'utiliser ou non un fournisseur externe. |

### P1-4 — Seuils écrits en dur dans le prompt

| | |
|---|---|
| **Problème** | Deux sources de vérité : le prompt et la base. |
| **Solution** | Le prompt ne contient plus aucun seuil ; ils sont injectés depuis le snapshot de règles, ou le prompt disparaît (recommandé, cf. mission 5). |
| **Critère d'acceptation** | Aucune valeur numérique réglementaire dans le code du prompt ; modification d'un seuil en base → changement de comportement sans redéploiement. |
| **Tests** | Recherche automatique de constantes interdites dans le module IA. |
| **Effort** | 1 j |
| **Validation humaine** | Risque : accord sur le retrait de l'avis IA du chemin de décision. |

### P1-5 — PD, LGD et perte attendue affichées sans calibration · **FAIT**

> **État** : retirées du contrat d'API (`DecisionEngineResult`), de l'explication du dossier, de l'anneau « PD » du composant `CreditDNA`, et des deux écrans de dossier. La règle `PD_MAX` est neutralisée deux fois : désactivée dans le référentiel (migration `0002_neutraliser_pd_max.sql`, appliquée) et ignorée par `evaluate_policy()` tant que `pd_is_calibrated` vaut `False`. 5 tests (`TestIndicateursNonExposes`, `TestReglePdMaxNeutralisee`).
>
> **Limite constatée** : cette version du code ne contient **aucun générateur de PDF** (ni ReportLab ni équivalent) — il n'y avait donc rien à retirer côté rapport. Le jour où un export sera ajouté, il devra être couvert par un test interdisant l'affichage d'une PD, d'une LGD ou d'une perte attendue sans mention de méthode.

| | |
|---|---|
| **Problème** | Le rapport PDF affiche une « PD » et une « perte attendue » qui ne sont pas des fréquences observées. |
| **Risque** | **Tromperie** : un lecteur y voit une mesure bancaire. C'est le point qui détruit la crédibilité du reste. |
| **Solution** | Retirer ces champs de l'interface et du PDF, ou les remplacer par « non disponible : aucun modèle calibré ». Neutraliser la règle `PD_MAX`. |
| **Critère d'acceptation** | Aucun rapport ne contient de probabilité de défaut ni de perte attendue sans mention de méthode. |
| **Tests** | Test sur le PDF généré : absence des libellés, ou présence de la mention obligatoire. |
| **Effort** | 1 j |
| **Validation humaine** | Risque : validation du choix de retrait. |

### P1-6 — Jeton stocké dans `localStorage`

| | |
|---|---|
| **Problème** | Un XSS vole le jeton et prend la session. |
| **Risque** | Compromission d'un compte analyste, accès au portefeuille. |
| **Solution** | Cookie `HttpOnly` + `Secure` + `SameSite=Strict`, ou jeton en mémoire + rafraîchissement par cookie ; expiration d'inactivité. |
| **Critère d'acceptation** | `document.cookie` et `localStorage` ne contiennent aucun jeton ; déconnexion effective côté serveur. |
| **Tests** | Test front (absence de jeton dans le stockage) + test d'expiration. |
| **Effort** | 2–3 j (front + API) |
| **Validation humaine** | RSSI : politique de session. |

### P1-7 — Suivi de remboursement modifiable par n'importe quel analyste

| | |
|---|---|
| **Problème** | Les données qui serviront de **résultats observés** sont modifiables sans contrôle ni source. |
| **Risque** | Un futur modèle apprend sur des données fausses ; impossible de le prouver. |
| **Solution** | Rôle `back_office` dédié, écriture avec source et pièce, journalisation avant/après, interdiction pour `analyst`. |
| **Critère d'acceptation** | Un analyste ne peut pas modifier un statut de remboursement ; toute modification porte un auteur et une source. |
| **Tests** | `403` pour analyste, succès pour back-office, ligne d'audit avec avant/après. |
| **Effort** | 2 j |
| **Validation humaine** | Opérations : qui saisit le suivi, à partir de quelle source. |

### P1-8 — `admin` peut décider un crédit

| | |
|---|---|
| **Problème** | `require_decision_role` autorise `admin`. |
| **Solution** | Retirer `admin` des rôles décisionnaires ; l'administration technique ne décide pas. |
| **Critère d'acceptation** | Un admin reçoit `403` sur une décision de crédit. |
| **Tests** | 1 test. |
| **Effort** | 0,2 j |
| **Validation humaine** | Contrôle interne : confirmation. |

### P1-9 — TEG : cas non couverts

| | |
|---|---|
| **Problème** | La formule actuelle suppose des mensualités constantes ; différés et échéances irrégulières ne sont pas traités. |
| **Solution** | Calcul sur flux datés (XIRR), paramètres produit (assurance sur capital initial/restant dû), arrondi avant résolution. |
| **Critère d'acceptation** | 20 cas de test (dont différé, taux zéro, 1 mois, 84 mois) validés contre un calcul indépendant, écart ≤ 0,01 point. |
| **Tests** | Jeu de 20 cas. |
| **Effort** | 3–4 j |
| **Validation humaine** | Conformité + produits : conventions de calcul. |

### P1-10 — Journalisation applicative insuffisante

| | |
|---|---|
| **Problème** | Hors appels IA, peu de trace ; pas de `request_id`, pas d'avant/après. |
| **Solution** | Journal structuré, `request_id` propagé, avant/après sur les tables sensibles, table d'audit append-only. |
| **Critère d'acceptation** | Une décision peut être reconstituée intégralement (qui, quand, quoi, avec quelles règles). |
| **Tests** | Test d'intégration : décision → lignes d'audit attendues. |
| **Effort** | 3–5 j |
| **Validation humaine** | Audit interne : preuves attendues. |

---

## P2 — Avant mise en production

| Réf. | Problème | Risque | Solution | Critère d'acceptation | Effort | Validation |
|---|---|---|---|---|---|---|
| **P2-1** | Pas de MFA | prise de compte | TOTP pour rôles décisionnaires | connexion sans second facteur refusée | 3 j | RSSI |
| **P2-2** | Pas de migrations outillées | dérive de schéma | Alembic, migration testée en recette | schéma recréé depuis zéro | 2 j | — |
| **P2-3** | Pas de CI | régression silencieuse | tests + `pip-audit` + `npm audit` + build à chaque commit | pipeline bloquant sur échec | 1–2 j | — |
| **P2-4** | Pas de sauvegarde testée | perte de données | sauvegarde quotidienne chiffrée + test de restauration trimestriel | restauration documentée et chronométrée | 2 j | DSI |
| **P2-5** | Pas d'intégration annuaire | comptes orphelins | LDAP/OIDC | départ d'un agent = accès coupé | 3–5 j | DSI |
| **P2-6** | Pièces jointes non contrôlées | malware, fuite | scan antivirus, empreinte SHA-256, stockage référencé | fichier infecté refusé | 2–3 j | RSSI |
| **P2-7** | Pas de séparation des environnements | données de prod en dev | environnements distincts, anonymisation | aucune donnée réelle hors production | 2 j | DSI |
| **P2-8** | Personnes morales sans analyse financière | cible non couverte | états financiers, ratios, garanties, notation **définie par la banque** | dossier PM instruit sur 3 exercices, DSCR calculé | 15–25 j | Risque |
| **P2-9** | Pas de supervision | panne silencieuse | métriques, alertes, tableau de bord d'exploitation | alerte sur indisponibilité et sur pics d'échecs de connexion | 2 j | DSI |

---

## P3 — Après le pilote

| Réf. | Sujet | Effort | Note |
|---|---|---|---|
| **P3-1** | Notifications (décision, complément requis) | 2 j | messagerie interne |
| **P3-2** | Export réglementaire / reporting | 3–5 j | dépend du format demandé (H4) |
| **P3-3** | Recherche avancée, filtres, vues sauvegardées | 3 j | confort |
| **P3-4** | Accessibilité et internationalisation | 3 j | — |
| **P3-5** | Documentation utilisateur et formation | 3–5 j | condition d'adoption réelle |
| **P3-6** | Tests de charge | 2 j | avant montée en volume |
| **P3-7** | Analyse de risque de réidentification (si IA externe) | 3 j | prérequis à l'option D |

---

## Séquencement recommandé

```
Semaine 1     P0-8 (migration, propriétaire de la base) · P1-3 · P1-5 · P1-8
Semaines 2-3  P1-2 (DDL + Alembic) · P1-1 (règles versionnées) · P1-4
Semaines 4-5  P1-6 (session) · P1-7 (back-office) · P1-10 (audit)
Semaines 6-7  P1-9 (TEG complet) · P2-1 · P2-3
Semaines 8-10 P2-2 · P2-4 · P2-5 · P2-7 · P2-9
Ensuite       P2-8 (personnes morales) — le chantier le plus long
```

**Règle de conduite** : ne pas commencer P2-8 (personnes morales) avant P1-1 (règles versionnées). Construire une analyse financière sur un moteur de règles non versionné revient à ajouter de la surface à un défaut existant.

---

## Validation humaine — récapitulatif

| Qui | Ce qu'il doit valider | Quand |
|---|---|---|
| **Conformité / Juridique** | calcul du TEG, information du client, base légale ARTCI, transferts | avant pilote |
| **Risque** | retrait de la PD affichée, seuils, future validation de modèle | avant pilote |
| **Contrôle interne** | séparation des tâches, délégations, dérogations | avant pilote |
| **RSSI** | session, MFA, hébergement, tests d'intrusion | avant production |
| **DSI** | annuaire, sauvegardes, environnements, supervision | avant production |
| **Comité de crédit** | version initiale des règles et approbateur désigné | avant pilote |

**Ce qu'aucune ligne de ce plan ne remplace** : la politique de crédit de la banque. Le plan rend l'outil **capable** de l'appliquer et de le prouver. Il ne dit pas quelle politique appliquer — et c'est très bien ainsi : un outil qui prétend définir la politique d'une banque est un outil qu'aucune banque ne doit acheter.
