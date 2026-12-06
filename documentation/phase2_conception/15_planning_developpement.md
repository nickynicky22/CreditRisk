# Livrable 15 — Planning de développement

**Projet** : CreditRisk AI.
**Date** : 6 décembre 2026.
**Étape couverte** : 2.17.

---

## 1. Principe

Le planning est découpé en **lots livrables**, puis en **sprints de deux
semaines**. Chaque lot se termine par une démonstration et une mise à jour de
la documentation. Aucun lot n'est déclaré terminé sans tests verts.

Les dépendances bancaires (politique, délégation, ARTCI, homologation) sont
sur le chemin critique et ne dépendent pas de l'équipe de développement.

---

## 2. Lots déjà livrés

| Lot | Contenu | État |
|---|---|---|
| 1 | Socle, authentification, périmètres, séparation des tâches | Livré |
| 2 | Dossier, états, identité, TEG, migrations | Livré |
| 2B | Éligibilité personne physique, capacité, stress | Livré |
| 2C | Versionnement des règles, dérogations, codes de refus | Livré |
| 2D | Pièces, KYC bloquant, participants | Livré |
| 2E | Personnes liées, compléments | Livré |
| 3A | Personnes morales | Livré |
| 3B | Ratios PM | Livré |
| 3C | Parcours PM, délégation, rapport | Livré |
| 4 | IA hors décision, désactivation par défaut | Livré |
| 4B | Résultats observés, équité, rejeu de recette | Livré |
| 5 | Exploitation, Docker, sauvegardes, CI | Livré |
| 5B | Sessions, MFA, audit chaîné | Livré |
| 5C | Reporting, états mensuels | Livré |
| 6 | Dossier documentaire et recette | Livré |
| P0/P1/P2 | Correctifs sécurité, gouvernance, migrations | Livré |

**Reste à faire** : sécurité résiduelle, gouvernance par montant, TEG sur flux
datés, import de fichier, recette et documentation de pilote.

---

## 3. Backlog restant

| Réf. | Tâche | Effort | Priorité | Dépendance |
|---|---|---|---|---|
| B01 | Antivirus sur les pièces | 2 j | Must | Aucune |
| B02 | Secrets hors `.env` (coffre) | 2 j | Must | DSI |
| B03 | Limitation de débit générale | 3 j | Must | Aucune |
| B04 | Chiffrement au repos documenté | 1 j | Must | Infrastructure |
| B05 | Test de restauration tracé | 2 j | Must | Infrastructure |
| B06 | TEG sur flux datés (XIRR) | 8 j | Must | Aucune |
| B07 | Machine à états stricte | 8 j | Must | Aucune |
| B08 | Matrice de délégation par montant | 6 j | Must | Grille banque |
| B09 | Import de fichier core banking | 15 j | Should | Format banque |
| B10 | Recette : 20 dossiers + 12 scénarios UAT | 8 j | Must | Politique banque |
| B11 | Documentation utilisateur et runbook | 5 j | Must | Aucune |
| B12 | Pentest et corrections | 5 j | Must | Prestataire |
| B13 | Tests end-to-end navigateur | 5 j | Should | Aucune |
| B14 | Mesure de couverture et seuil | 2 j | Should | Aucune |
| B15 | Test de charge | 3 j | Should | Environnement |
| B16 | Annuaire LDAP/AD | 8 j | Should | DSI |
| B17 | BIC réel | 10 j | Should | Contrat |
| B18 | Notifications client | 5 j | Could | SMTP |
| **Total** | | **~98 j** | | |

Le chemin critique avant pilote représente **environ 72 jours-homme** (B01–B12
hors B09, B13–B15), conformément au livrable 6 de la phase 1.

---

## 4. Sprints

Hypothèse : 2 personnes (1 développeur, 1 référent métier/QA à mi-temps), 10
jours ouvrés par sprint, capacité utile 8 j par personne et par sprint.

| Sprint | Dates | Contenu | Livrable |
|---|---|---|---|
| **S0** | 7–18 déc. 2026 | Entretiens de validation, dossier RSSI, cadrage pilote | Comptes rendus, dossier d'homologation ouvert |
| **S1** | 5–16 jan. 2027 | B01, B02, B03, B04, B05 | Sécurité de base fermée |
| **S2** | 19–30 jan. | B06, B07 | TEG flux datés, machine à états |
| **S3** | 2–13 fév. | B08, B11 | Délégation, documentation |
| **S4** | 16–27 fév. | B09, B10 | Import, recette |
| **S5** | 2–13 mars | B12, B14, B13 | Pentest, corrections, E2E |
| **S6** | 16–27 mars | B15, préparation pilote, formation | Pilote prêt |
| **P1–P3** | avril–juin | Pilote 12 semaines | Mesures, incidents, bilan |
| **Bilan** | fin juin | Décision de généralisation | Go / no-go |

### 4.1 Jalons

| Jalon | Date cible | Critère |
|---|---|---|
| **M0 — Cadrage validé** | 18 déc. 2026 | 10 entretiens, 3 institutions |
| **M1 — MVP accepté** | 27 fév. 2027 | 12 critères d'acceptation |
| **M2 — Sécurité validée** | 13 mars | Pentest, 0 critique |
| **M3 — Pilote lancé** | début avril | Autorisation, données, formation |
| **M4 — Bilan pilote** | fin juin | Mesures, décision |
| **M5 — Généralisation** | septembre 2027 | 2e client ou extension |

---

## 5. Dépendances externes

| Dépendance | Responsable | Impact si absente | Délai |
|---|---|---|---|
| Politique de crédit datée | Banque | Seuils `draft`, pas de production | 2–4 sem. |
| Grille de délégation | Banque | B08 bloqué | 2–4 sem. |
| Définition du défaut | Banque | Suivi non exploitable | 2–6 sem. |
| Autorisation d'installation | RSSI | Pas de pilote | 4–8 sem. |
| Récépissé ARTCI | Banque | Pas de données réelles | 4–12 sem. |
| Prestataire de pentest | Éditeur | M2 retardé | 2–3 sem. |
| Format d'import core banking | DSI | B09 reporté | 2–4 sem. |

---

## 6. Organisation de l'équipe

| Rôle | Charge | Responsabilité |
|---|---|---|
| Développeur senior | 1 ETP | Backend, sécurité, migrations |
| Développeur frontend | 0,3 ETP | Interface, accessibilité |
| Référent métier / QA | 0,5 ETP | Recette, règles, formation |
| Chef de projet | 0,2 ETP | Planning, banque, documentation |
| RSSI banque | Ponctuel | Homologation |
| Prestataire pentest | Ponctuel | Test d'intrusion |

### 6.1 RACI simplifié

| Activité | Éditeur | Banque | RSSI |
|---|---|---|---|
| Développement | R/A | I | I |
| Règles métier | C | A | I |
| Recette | R | A | I |
| Homologation | C | R | A |
| Données personnelles | C | A | C |
| Pilote | R | A | C |

R = réalise, A = approuve, C = consulté, I = informé.

---

## 7. Règles de gestion du planning

| Règle | Application |
|---|---|
| Un sprint = un objectif démontrable | Pas de sprint « divers » |
| Pas de nouvelle fonctionnalité Must en cours de sprint | Changement renvoyé au backlog |
| Tout retard > 3 j est signalé | Replanification explicite |
| Les dépendances bancaires sont suivies chaque semaine | Revue de projet |
| 15 % de marge par sprint | Aléas |
| Un lot n'est terminé que si la documentation est à jour | Definition of Done |

---

## 8. Critères de mise en production

| Critère | Vérification |
|---|---|
| 12 critères d'acceptation du MVP | Recette |
| Pentest sans faille critique | Rapport |
| Test de restauration réussi | Compte rendu daté |
| Politique et délégations approuvées | Documents signés |
| Autorisation ARTCI | Récépissé |
| Formation des utilisateurs | Feuille de présence |
| Supervision et alertes actives | Capture |
| Procédure d'incident signée | Document |

---

## 9. Risques de planning

| Risque | Prob. | Impact | Mitigation |
|---|---|---|---|
| Documents bancaires en retard | Élevée | Élevé | Démarrer S0 immédiatement, seuils `draft` |
| Homologation longue | Élevée | Élevé | Dossier RSSI dès S0 |
| Périmètre qui s'élargit | Élevée | Moyen | Backlog contractuel, critères A1–A12 |
| Indisponibilité du référent métier | Moyenne | Moyen | Documentation, binôme |
| Correction de pentest lourde | Faible | Élevé | Marge de 2 semaines |
| Données de pilote insuffisantes | Moyenne | Moyen | Objectif 100 dossiers, suivi hebdomadaire |

---

## 10. Après le pilote

| Décision | Condition | Suite |
|---|---|---|
| Généraliser | Objectifs atteints, 0 incident critique | Déploiement multi-agences |
| Prolonger | Résultats prometteurs, données insuffisantes | 3 mois de plus |
| Arrêter | Adoption faible ou risque avéré | Retour au processus manuel documenté |

La clause d'arrêt doit être écrite **avant** le pilote, pas après.
