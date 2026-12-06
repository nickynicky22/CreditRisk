# Livrable 2 — User Stories

**Projet** : CreditRisk AI.
**Date** : 6 décembre 2026.
**Étape couverte** : 2.2.

**Format** : `En tant que <rôle>, je veux <action>, afin de <bénéfice>.`
Chaque story porte un identifiant, une priorité MoSCoW et un critère
d'acceptation vérifiable.

**Statut** : `Livré` = comportement présent et testé ; `Partiel` = présent avec
une limite ; `À faire`.

---

## Épopée A — Accès et sécurité

| ID | Story | Priorité | Critère d'acceptation | Statut |
|---|---|---|---|---|
| US-A1 | En tant qu'utilisateur, je veux me connecter avec mon compte, afin d'accéder à mon périmètre. | Must | Session créée, cookie HttpOnly, message d'erreur non discriminant | Livré |
| US-A2 | En tant qu'utilisateur, je veux saisir un code TOTP, afin de protéger les actions sensibles. | Must | Rôles décisionnaires bloqués sans MFA | Livré |
| US-A3 | En tant qu'utilisateur, je veux être déconnecté après 15 minutes d'inactivité, afin de limiter l'exposition. | Must | Session expirée, 401, redirection | Livré |
| US-A4 | En tant qu'utilisateur, je veux révoquer mes sessions, afin de couper un accès suspect. | Should | Sessions révoquées côté serveur | Livré |
| US-A5 | En tant qu'administrateur, je veux créer et désactiver un compte, afin de gérer les arrivées et départs. | Must | Compte créé, rôle valide, désactivation immédiate | Livré |
| US-A6 | En tant qu'administrateur, je veux ne pas accéder au contenu des dossiers, afin de respecter la séparation des tâches. | Must | 403 sur toute fiche ou dossier | Livré |
| US-A7 | En tant qu'utilisateur, je veux être verrouillé après 5 échecs, afin de résister au bourrage d'identifiants. | Must | 429 + `Retry-After`, tentative journalisée | Livré |

## Épopée B — Client et dossier

| ID | Story | Priorité | Critère d'acceptation | Statut |
|---|---|---|---|---|
| US-B1 | En tant que chargé de clientèle, je veux créer une fiche personne physique, afin d'instruire un crédit. | Must | Champs obligatoires contrôlés, fiche accessible à son auteur | Livré |
| US-B2 | En tant que chargé de clientèle, je veux créer une fiche personne morale, afin d'instruire un crédit d'entreprise. | Must | RCCM, forme juridique, secteur, effectif enregistrés | Livré |
| US-B3 | En tant que chargé de clientèle, je veux être alerté d'un doublon, afin d'éviter deux fiches pour un même client. | Must | Refus sur pièce ou RCCM normalisés | Livré |
| US-B4 | En tant que chargé de clientèle, je veux déposer des pièces, afin de justifier le dossier. | Must | PDF/JPEG/PNG, 5 Mo max, signature vérifiée | Livré |
| US-B5 | En tant que chargé de clientèle, je veux voir qu'une pièce est expirée, afin de la renouveler avant l'analyse. | Must | Statut visible, blocage si obligatoire | Livré |
| US-B6 | En tant que chargé de clientèle, je veux ajouter un co-emprunteur ou une caution, afin de refléter le montage réel. | Should | Participant rattaché au dossier | Livré |
| US-B7 | En tant que chargé de clientèle, je veux consulter la complétude d'un dossier d'entreprise, afin de savoir quoi demander. | Should | Liste des éléments manquants | Livré |

## Épopée C — Analyse et calculs

| ID | Story | Priorité | Critère d'acceptation | Statut |
|---|---|---|---|---|
| US-C1 | En tant que chargé de clientèle, je veux lancer l'analyse en un clic, afin d'obtenir les 9 étapes. | Must | 9 étapes journalisées avec statut | Livré |
| US-C2 | En tant que chargé de clientèle, je veux voir le taux d'endettement et le reste à vivre, afin de situer le dossier. | Must | Valeurs calculées, pas saisies | Livré |
| US-C3 | En tant que chargé de clientèle, je veux un calcul de TEG fiable, afin de ne pas dépasser l'usure. | Must | TEG actuariel, frais et assurance inclus | Partiel (flux datés) |
| US-C4 | En tant que chargé de clientèle, je veux que le dossier soit refusé si le TAEG dépasse le plafond, afin de respecter la réglementation. | Must | 422 à la création, 409 au blocage | Livré |
| US-C5 | En tant que chargé de clientèle, je veux tester la capacité sous stress, afin de voir la sensibilité du dossier. | Should | Scénarios de stress enregistrés | Livré |
| US-C6 | En tant qu'analyste PME, je veux les ratios d'une entreprise, afin d'évaluer sa solidité. | Must | DSCR, levier, autonomie, BFR calculés | Livré |
| US-C7 | En tant qu'analyste PME, je veux voir la concentration clients, afin d'identifier une dépendance. | Should | Part des 3 premiers clients | Livré |
| US-C8 | En tant qu'utilisateur, je veux qu'aucune PD ne soit affichée comme une mesure, afin de ne pas induire en erreur. | Must | Règle PD inactive, mention « non disponible » | Livré |

## Épopée D — Politique et gouvernance

| ID | Story | Priorité | Critère d'acceptation | Statut |
|---|---|---|---|---|
| US-D1 | En tant que responsable des risques, je veux créer une version de règle, afin de faire évoluer la politique. | Must | Version en attente, auteur tracé | Livré |
| US-D2 | En tant qu'approbateur, je veux approuver une version, afin de la rendre applicable. | Must | Approbateur ≠ auteur, date et référence | Livré |
| US-D3 | En tant qu'auditeur, je veux voir la version appliquée à un dossier, afin de justifier la décision. | Must | Code règle → version, instantané | Livré |
| US-D4 | En tant que chargé de clientèle, je veux demander une dérogation motivée, afin de traiter un cas limite. | Must | Motif ≥ 20 caractères, écart ≤ 10 points de DTI | Livré |
| US-D5 | En tant que superviseur, je veux approuver ou refuser une dérogation, afin d'en assumer la responsabilité. | Must | Demandeur ≠ approbateur, usure revérifiée | Livré |
| US-D6 | En tant que comité, je veux un code de refus obligatoire, afin que les refus soient exploitables. | Must | R01–R14 obligatoire | Livré |
| US-D7 | En tant que superviseur, je veux que la délégation par montant soit contrôlée, afin de ne pas décider hors périmètre. | Must | Refus si montant hors délégation | Partiel |
| US-D8 | En tant que superviseur, je veux ne pas pouvoir décider un dossier que j'ai saisi ou instruit, afin de respecter la séparation des tâches. | Must | 403 motivé | Livré |

## Épopée E — Décision et suivi

| ID | Story | Priorité | Critère d'acceptation | Statut |
|---|---|---|---|---|
| US-E1 | En tant que comité, je veux trancher un dossier en revue, afin de prendre la décision finale. | Must | Décision, motif, auteur, horodatage | Livré |
| US-E2 | En tant que chargé de clientèle, je veux suivre l'historique des statuts, afin de savoir où en est le dossier. | Must | Transitions avec acteur et date | Livré |
| US-E3 | En tant que back-office, je veux saisir un résultat observé, afin d'alimenter le suivi. | Must | Type, date, source, auteur | Livré |
| US-E4 | En tant que responsable des risques, je veux les indicateurs trimestriels, afin de suivre la qualité. | Should | Volumes, défauts, concordance | Livré |
| US-E5 | En tant que conformité, je veux un rapport d'équité, afin de détecter une discrimination. | Should | Taux par segment, seuil de fiabilité | Livré |
| US-E6 | En tant que contrôle interne, je veux rejouer le jeu de recette, afin de vérifier la cohérence du moteur. | Should | Rejeu exécuté, écarts listés | Livré |

## Épopée F — Reporting et administration

| ID | Story | Priorité | Critère d'acceptation | Statut |
|---|---|---|---|---|
| US-F1 | En tant qu'utilisateur habilité, je veux un tableau de bord, afin de voir volumes et décisions. | Must | Agrégats cohérents avec les dossiers | Livré |
| US-F2 | En tant que direction, je veux des états mensuels PDF/XLSX, afin de piloter sans données nominatives. | Should | Export agrégé, journalisé | Livré |
| US-F3 | En tant qu'auditeur, je veux exporter le dossier d'une personne, afin de répondre à une demande d'accès. | Should | Export DSAR, accès journalisé | Livré |
| US-F4 | En tant qu'auditeur, je veux consulter le journal d'audit, afin de reconstituer une décision. | Must | Journal chaîné, non modifiable | Livré |
| US-F5 | En tant qu'administrateur, je veux gérer les comptes et rôles, afin de maintenir les habilitations. | Must | Création, modification, désactivation | Livré |
| US-F6 | En tant qu'utilisateur, je veux une documentation de la méthode, afin de comprendre les calculs. | Could | Page Méthode accessible | Livré |

## Épopée G — Intégrations (V1)

| ID | Story | Priorité | Critère d'acceptation | Statut |
|---|---|---|---|---|
| US-G1 | En tant que chargé de clientèle, je veux importer un dossier depuis un fichier, afin d'éviter la double saisie. | Should | Import contrôlé, rejet des lignes invalides | À faire |
| US-G2 | En tant qu'analyste, je veux consulter un rapport BIC réel, afin de disposer de l'historique de crédit. | Should | Réponse fournisseur tracée | À faire |
| US-G3 | En tant qu'utilisateur, je veux me connecter via l'annuaire de la banque, afin de ne pas gérer un mot de passe de plus. | Should | OIDC/LDAP, désactivation automatique | Partiel |

---

## Priorisation

| Priorité | Nombre | Stories |
|---|---|---|
| Must | 26 | A1–A3, A5–A7, B1–B5, C1–C4, C6, C8, D1–D4, D6, D8, E1–E3, F1, F4, F5 |
| Should | 13 | A4, B6, B7, C5, C7, D5, D7, E4–E6, F2, F3, G1–G3 |
| Could | 1 | F6 |
| Won't (MVP) | — | Modèle statistique, portail client |

## Definition of Done

Une story est terminée si :

1. le comportement est couvert par un test automatisé ;
2. les permissions sont vérifiées par un test de refus ;
3. l'action est journalisée si elle modifie une donnée métier ;
4. le libellé est en français et les montants en FCFA ;
5. la documentation utilisateur est mise à jour si l'écran change ;
6. aucun secret ni donnée personnelle n'est écrit dans les journaux.
