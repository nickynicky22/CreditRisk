# Livrable 1 — Cahier des charges

**Projet** : CreditRisk AI.
**Version** : 1.0 — 6 décembre 2026.
**Étape couverte** : 2.1.

---

## 1. Objet

Le présent cahier des charges décrit l'application **CreditRisk AI**, destinée
à l'instruction du risque de crédit des personnes physiques et morales dans
une banque ou un établissement financier de l'UEMOA.

Il précise : le besoin, le périmètre, les acteurs, les exigences
fonctionnelles et non fonctionnelles, les contraintes, les critères
d'acceptation et les exclusions.

---

## 2. Contexte et besoin

### 2.1 Constat

Les décisions de crédit reposent sur des règles dispersées (notes internes,
tableurs, pratique des agences) et ne laissent pas de trace rejouable. Les
conséquences sont :

- hétérogénéité des décisions entre analystes et agences ;
- refus non motivés de façon opposable ;
- calcul du taux effectif global approximatif, alors que le plafond d'usure
  s'applique au taux effectif ;
- impossibilité de reconstituer une décision après changement de politique ;
- suivi des résultats observés non fiable, donc aucun futur modèle
  statistique calibré.

### 2.2 Réponse

Un poste d'instruction qui :
1. constitue un dossier unique (personne physique ou morale) ;
2. calcule de façon déterministe (endettement, reste à vivre, TEG, ratios) ;
3. applique une politique versionnée et approuvée ;
4. fait trancher un humain, dans sa délégation, avec un motif ;
5. conserve la preuve (instantané de règles, journal chaîné) ;
6. suit les résultats observés.

---

## 3. Périmètre

### 3.1 Inclus

| Domaine | Contenu |
|---|---|
| Clients | Personne physique, personne morale, identité, ménage, emploi, revenus, charges, engagements, actifs |
| Dossiers | Demande de crédit, type de produit, participants (co-emprunteur, caution) |
| Pièces | Dépôt PDF/JPEG/PNG, statut, expiration, blocage |
| Analyse | Moteur en 9 étapes, capacité de remboursement, stress, TEG, usure, analyse PM |
| Politique | Référentiel versionné, approbation, instantané, dérogations, codes de refus |
| Décision | Délégation, séparation des tâches, comité, motif, historique |
| Preuve | Journal d'audit chaîné, export PDF, rejeu |
| Pilotage | Tableau de bord, états mensuels PDF/XLSX, équité, qualité des données |
| Administration | Comptes, rôles, périmètre d'agence, MFA, sessions |

### 3.2 Exclu

- Décaissement, comptabilité, recouvrement.
- Modèle statistique de défaut et PD/LGD/EAD calibrées.
- Portail client et application mobile.
- Scoring externe vendu comme mesure bancaire.
- Connexion core banking synchrone (prévue en V1, en import de fichier).
- OCR des pièces.

---

## 4. Acteurs

| Acteur | Rôle dans le système |
|---|---|
| Chargé de clientèle (`analyst`) | Crée et instruit ses dossiers |
| Superviseur (`supervisor`) | Décide dans son agence, suit son périmètre |
| Direction PME (`pme_director`) | Seconde validation des dossiers d'entreprise |
| Comité de crédit (`credit_committee`) | Décide les dossiers hors délégation ou en revue |
| Back-office (`back_office`) | Saisit le suivi de remboursement |
| Conformité (`compliance_officer`) | Traite le KYC/LBC-FT, exporte les données personnelles |
| Risques (`risques`) | Crée les versions de règles |
| Contrôle interne (`controle_interne`) | Contrôle en lecture seule |
| Audit (`auditor`) | Lecture seule, rejeu des décisions |
| Direction (`direction`) | Agrégats uniquement |
| Administrateur (`admin`) | Comptes et configuration, aucun accès au contenu |
| Système | Moteur de règles, calculs, journal, notifications |

Détail des droits : livrable 3.

---

## 5. Exigences fonctionnelles

| Réf. | Exigence | Priorité | État |
|---|---|---|---|
| EF-01 | Créer une fiche client personne physique complète | Must | Livré |
| EF-02 | Créer une fiche client personne morale complète | Must | Livré |
| EF-03 | Refuser un doublon sur pièce d'identité ou RCCM normalisés | Must | Livré |
| EF-04 | Déposer et statuer sur les pièces justificatives | Must | Livré |
| EF-05 | Bloquer l'instruction si une pièce obligatoire est expirée ou rejetée | Must | Livré |
| EF-06 | Gérer co-emprunteur et caution | Should | Livré |
| EF-07 | Exécuter un moteur de décision en 9 étapes journalisées | Must | Livré |
| EF-08 | Calculer le taux d'endettement, le reste à vivre et la capacité avec stress | Must | Livré |
| EF-09 | Calculer un TEG actuariel, frais et assurance inclus | Must | Partiel (flux datés à ajouter) |
| EF-10 | Refuser un dossier au-dessus du plafond d'usure | Must | Livré |
| EF-11 | Appliquer les règles d'éligibilité personne physique | Must | Livré |
| EF-12 | Analyser les états financiers et ratios d'une entreprise | Must | Livré |
| EF-13 | Versionner les règles et exiger une approbation distincte | Must | Livré |
| EF-14 | Figer l'instantané des règles par dossier | Must | Livré |
| EF-15 | Gérer les dérogations avec motif et plafond | Must | Livré |
| EF-16 | Imposer un code de refus R01–R14 | Must | Livré |
| EF-17 | Appliquer la délégation par rôle et montant | Must | Partiel (matrice à alimenter) |
| EF-18 | Interdire à un utilisateur de décider son propre dossier | Must | Livré |
| EF-19 | Conserver un journal d'audit chaîné | Must | Livré |
| EF-20 | Suivre les résultats observés et l'équité | Must | Livré |
| EF-21 | Produire un tableau de bord et des états mensuels | Should | Livré |
| EF-22 | Gérer les comptes, rôles et périmètre | Must | Livré |
| EF-23 | Imposer la MFA aux rôles décisionnaires | Must | Livré |
| EF-24 | Exporter le dossier d'une personne (DSAR) | Should | Livré |
| EF-25 | Import de fichier depuis le core banking | Should | À faire (V1) |
| EF-26 | Appliquer une machine à états stricte : transitions et rôles autorisés | Must | Livré |
| EF-27 | Notifier le client à chaque changement de statut | Could | Partiel (envoi SMTP prêt, désactivé par défaut) |
| EF-28 | Notifier en interne les rôles qui doivent agir | Could | Livré |
| EF-29 | Gérer son propre compte (nom, mot de passe) | Should | Livré |

---

## 6. Exigences non fonctionnelles

| Réf. | Exigence | Cible | Vérification |
|---|---|---|---|
| ENF-01 | Déterminisme des calculs | Mêmes entrées + même version = même résultat | Tests + rejeu |
| ENF-02 | Traçabilité | 100 % des décisions avec auteur, version, instantané | Requête + test |
| ENF-03 | Sécurité des sessions | Cookie HttpOnly, inactivité 15 min, révocation | Test |
| ENF-04 | MFA | TOTP pour les rôles décisionnaires | Test |
| ENF-05 | Cloisonnement | Périmètre par portefeuille ou agence | Tests |
| ENF-06 | Performance | Réponse API < 1 s sur 95 % des lectures courantes | À mesurer |
| ENF-07 | Volumétrie | 200 dossiers/mois, 30 utilisateurs simultanés | Dimensionnement |
| ENF-08 | Disponibilité | 99,5 % en heures ouvrées | Supervision |
| ENF-09 | Sauvegarde | RPO 24 h, RTO 4 h | Test de restauration |
| ENF-10 | Accessibilité | Contraste AA, navigation clavier | Revue |
| ENF-11 | Langue | Français, montants en FCFA | Revue |
| ENF-12 | Portabilité | Installation Docker sur Linux | Procédure |
| ENF-13 | Maintenabilité | Tests automatisés, migrations versionnées | CI |

---

## 7. Contraintes

| Contrainte | Nature | Conséquence |
|---|---|---|
| Plafond d'usure 14 % banques / 24 % SFD | Réglementaire | Contrôle obligatoire sur le TAEG |
| Loi n°2013-450 et ARTCI | Réglementaire | Hébergement local, base légale, transferts encadrés |
| Pas d'historique de crédit exploitable | Données | Aucun modèle statistique promis |
| Politique de crédit non fournie | Métier | Seuils marqués `draft`, non utilisables en production |
| Installation chez la banque | Technique | Pas de multi-tenant, pas de SaaS imposé |
| Équipe réduite | Ressources | Priorisation stricte, pas de développement inutile |
| Délai de pilote | Projet | 6 à 8 mois, dépendances bancaires incluses |

---

## 8. Critères d'acceptation

L'application est acceptée pour un pilote si :

1. un dossier personne physique et un dossier personne morale sont instruits
   de bout en bout ;
2. le TEG est vérifié contre un calcul indépendant (écart ≤ 0,01 point) ;
3. un dossier au-dessus du plafond d'usure est refusé ;
4. toute décision porte une version de règles, un instantané, un auteur et un
   motif ;
5. nul ne peut décider son propre dossier ;
6. le journal d'audit est chaîné et non modifiable par l'application ;
7. la MFA est active pour les rôles décisionnaires ;
8. l'installation est reproductible sur une machine vierge ;
9. une sauvegarde est restaurée avec succès et le test est daté ;
10. aucune donnée réelle ne sort du périmètre autorisé.

Les critères 2, 8 et 9 sont **partiels** au 6 décembre 2026 (voir livrable 14).

---

## 9. Livrables attendus du projet

| Livrable | Destinataire |
|---|---|
| Application backend et frontend | Banque |
| Migrations et script d'installation | DSI |
| Documentation utilisateur et administrateur | Utilisateurs |
| Documentation API | Intégrateurs |
| Dossier de recette | Comité de projet |
| Plan de sécurité et procédures | RSSI |
| Registre des traitements | Conformité |

---

## 10. Glossaire

| Terme | Définition |
|---|---|
| **DTI** | Taux d'endettement : échéances / revenus |
| **PTI** | Poids de l'échéance dans le revenu |
| **Reste à vivre** | Revenu moins charges moins échéances |
| **TEG / TAEG** | Taux effectif global, frais et assurance inclus |
| **DSCR** | Couverture du service de la dette |
| **BIC** | Bureau d'Information sur le Crédit |
| **KYC** | Connaissance du client |
| **Instantané** | Copie figée des règles appliquées à un dossier |
| **Dérogation** | Acceptation tracée d'un écart à une règle |
| **DSAR** | Demande d'accès d'une personne à ses données |

---

## 11. Références

- `documentation/phase1_cadrage/` — cadrage, marché, MVP, coûts.
- `documentation/audit_2026/04_architecture_cible.md` — architecture cible.
- `documentation/lot6_dossier_documentaire_et_recette.md` — recette.
- `documentation/phase2_conception/api/openapi.json` — API générée.
