# Livrable 3 — Analyse des utilisateurs

**Projet** : CreditRisk AI.
**Date** : 6 décembre 2026.
**Étapes couvertes** : 1.2 définir la cible, 1.3 étudier le besoin,
1.12 valider l'idée.

---

## 1. Statut de l'étude — à lire en premier

| Élément | Statut réel |
|---|---|
| Personas documentés | **Oui**, à partir des rôles du produit et des pratiques bancaires connues |
| Entretiens utilisateurs réalisés | **Non — 0 entretien formel tracé** |
| Besoins validés par des utilisateurs | **Non** : ce sont des hypothèses |
| Tests d'utilisabilité | **Non** |
| Protocole de validation prêt | **Oui**, §7 |

Ce document ne prétend donc pas décrire « ce que veulent les utilisateurs ».
Il décrit **ce que le produit suppose**, et fournit le protocole pour le
confirmer ou l'infirmer. Tant que les entretiens ne sont pas faits, toute
affirmation sur les besoins doit être lue comme une hypothèse.

---

## 2. Les utilisateurs, par rôle

### 2.1 Analyste crédit — l'utilisateur principal

| Élément | Description |
|---|---|
| Contexte | 10 à 40 dossiers par mois, mélange de particuliers et de PME, pression sur le délai |
| Objectif | Monter un dossier complet, calculer juste, proposer une décision défendable |
| Tâches actuelles | Collecte des pièces par e-mail, ressaisie dans un tableur, calcul manuel du TEG, rédaction d'une note |
| Douleurs | Pièces manquantes découvertes tard ; recalcul du TEG à chaque changement de taux ; seuils différents selon le chef d'agence ; obligation de justifier un refus sans base écrite |
| Attentes | Saisie unique, calcul automatique, liste de pièces, explication du refus générée depuis les règles |
| Craintes | « Encore un outil qui double la saisie » ; perdre la possibilité de gérer les cas particuliers |
| Mesure de succès | Temps de montage d'un dossier, nombre d'allers-retours, contestation par le comité |
| Rôle dans le produit | `analyst` |

### 2.2 Responsable d'agence / des engagements

| Élément | Description |
|---|---|
| Objectif | Homogénéité entre agences, maîtrise du risque, délai |
| Douleurs | Décisions hétérogènes, impossibilité de comparer les pratiques, dérogations non tracées |
| Attentes | Tableau de bord par agence, taux d'accord, taux de dérogation, dossiers en retard |
| Craintes | Perdre la souplesse commerciale, être responsable d'un outil qu'il ne comprend pas |
| Mesure de succès | Écart de taux d'accord entre agences, délai médian |
| Rôle dans le produit | `supervisor` / `admin` selon l'organisation |

### 2.3 Membre du comité de crédit

| Élément | Description |
|---|---|
| Objectif | Décider vite sur des dossiers complets, engager sa responsabilité à bon escient |
| Douleurs | Dossiers inégaux, informations dispersées, décisions passées impossibles à reconstituer |
| Attentes | Synthèse fiable, règles explicites, historique des décisions, motif de refus normalisé |
| Craintes | Recevoir une « recommandation » opaque qu'il devrait suivre |
| Mesure de succès | Temps de comité par dossier, taux de décisions annulées |
| Rôle dans le produit | `credit_committee` |

### 2.4 Conformité / LBC-FT

| Élément | Description |
|---|---|
| Objectif | KYC complet avant instruction, traçabilité des vérifications, absence de données dispersées |
| Douleurs | Vérifications faites après l'analyse, preuves non conservées, pièces expirées |
| Attentes | KYC bloquant, statut des pièces, journal des vérifications, périmètre d'accès |
| Craintes | Un outil qui contourne le blocage pour tenir un délai commercial |
| Mesure de succès | Nombre de dossiers instruits avec KYC incomplet (cible : 0) |
| Rôle dans le produit | `compliance_officer` |

### 2.5 Audit interne / contrôle permanent

| Élément | Description |
|---|---|
| Objectif | Prouver qu'une décision était conforme à la politique du jour |
| Douleurs | Journal modifiable, règles changées sans historique, absence de séparation des tâches |
| Attentes | Journal chaîné, instantané de règles, accès en lecture seule, export |
| Craintes | Un journal applicatif qui ne vaut pas preuve |
| Mesure de succès | Temps pour reconstituer un dossier, nombre d'écarts constatés |
| Rôle dans le produit | `auditor` |

### 2.6 DSI / RSSI

| Élément | Description |
|---|---|
| Objectif | Installer sans risque, maîtriser les accès, éviter toute sortie de données |
| Douleurs | Projets qui exigent un cloud étranger, secrets en clair, absence de MFA, dépendances non maîtrisées |
| Attentes | Installation documentée, PostgreSQL, SSO, MFA, sauvegardes testées, pas de LLM par défaut |
| Craintes | Un éditeur qui ne peut pas répondre à un questionnaire sécurité |
| Mesure de succès | Délai d'homologation, nombre de vulnérabilités critiques |
| Rôle dans le produit | Administrateur technique, pas décideur |

### 2.7 Direction générale

| Élément | Description |
|---|---|
| Objectif | Croissance maîtrisée du portefeuille, coût par dossier, qualité du risque |
| Douleurs | Pas de vision consolidée, provisions subies, délais commerciaux |
| Attentes | Indicateurs mensuels, comparaison entre segments, preuve d'équité |
| Craintes | Un projet informatique sans retour mesurable |
| Mesure de succès | Taux de défaut, délai, coût par dossier |
| Rôle dans le produit | Lecture des rapports de direction |

---

## 3. Parcours utilisateur cible

### 3.1 Parcours « dossier complet »

| Étape | Acteur | Ce qui se passe | Point de douleur supprimé |
|---|---|---|---|
| 1 | Analyste | Crée le client (PP ou PM), saisit identité, revenus, charges | Une seule fiche, déduplication |
| 2 | Analyste | Dépose les pièces (PDF/JPEG/PNG, 5 Mo max) | Statut visible, pièce expirée signalée |
| 3 | Système | Vérifie le KYC et bloque si nécessaire | KYC avant instruction, pas après |
| 4 | Analyste | Lance l'analyse : 9 étapes calculées et journalisées | Plus de calcul manuel du TEG ou du DTI |
| 5 | Système | Applique les règles versionnées, fige l'instantané | Refus explicable avec la bonne version |
| 6 | Analyste | Propose une décision ou transmet au comité | Séparation des tâches |
| 7 | Comité | Tranche dans sa délégation, motif obligatoire | Décision attribuée |
| 8 | Système | Écrit la décision, le journal, permet l'export | Preuve rejouable |
| 9 | Back-office | Saisit le résultat observé (remboursement, retard, défaut) | Base d'un futur modèle |

### 3.2 Parcours « dossier refusé puis représenté »

Le produit trace la première décision, interdit la réécriture, et permet une
nouvelle décision qui référence l'ancienne. C'est un besoin d'audit, pas un
confort.

### 3.3 Parcours « contrôle interne »

L'auditeur ouvre un dossier de mars 2026, consulte la version de règles
appliquée, l'instantané, l'auteur de chaque transition, et rejoue le calcul.
Objectif : moins de 10 minutes pour reconstituer la décision.

---

## 4. Jobs to be done

| Job | Formulation | Ce que l'utilisateur « embauche » |
|---|---|---|
| Décider juste | « Quand je reçois un dossier, je veux savoir s'il respecte la politique, pour ne pas engager la banque à tort. » | Un moteur de règles lisible |
| Décider vite | « Quand un client attend, je veux éviter les allers-retours, pour ne pas le perdre. » | Une liste de pièces et un calcul automatique |
| Prouver | « Quand l'audit me demande pourquoi, je veux montrer la règle et la version, pour ne pas reconstituer de mémoire. » | Instantané + journal |
| Homogénéiser | « Quand deux agences traitent le même cas, je veux le même résultat. » | Référentiel unique |
| Suivre | « Quand je regarde mon portefeuille, je veux voir les défauts par segment. » | Résultats observés + équité |

---

## 5. Hypothèses de besoin à valider

| N° | Hypothèse | Importance | Comment la tester | Signal d'infirmation |
|---|---|---|---|---|
| B1 | Le délai d'instruction est un irritant majeur | **P0** | Mesurer le délai réel sur 20 dossiers | Délai déjà < 48 h et non contesté |
| B2 | Les décisions sont hétérogènes entre analystes | **P0** | Faire trancher 5 dossiers identiques par 3 analystes | Décisions identiques |
| B3 | L'audit demande des preuves de rejouabilité | **P0** | Question F7 du questionnaire v2 | « Le journal applicatif suffit » |
| B4 | Le calcul du TEG est une source d'erreur | **P1** | Recalculer 10 dossiers récents | TEG déjà contrôlé par un outil |
| B5 | Les PME sont mal couvertes par les outils actuels | **P1** | Entretien direction des engagements | Outil PME déjà satisfaisant |
| B6 | Une installation chez la banque est préférée au SaaS | **P1** | Entretien DSI/RSSI | SaaS accepté sans condition |
| B7 | Les analystes accepteront un outil qui ne « note » pas | **P0** | Démonstration + réaction | Exigence d'un score unique |
| B8 | Le budget existe (10–20 M FCFA/an) | **P0** | Test de prix | Budget < 5 M FCFA |

---

## 6. Risques d'adoption

| Risque | Cause | Mitigation |
|---|---|---|
| Double saisie | L'outil ne reprend pas les données du core banking | Import de fichier dès le pilote, connecteur ensuite |
| Rejet par les analystes | Perception de contrôle, perte d'autonomie | Démontrer que l'outil calcule et explique, ne sanctionne pas |
| Contournement | Pression commerciale sur les exceptions | Dérogation tracée et plafonnée, pas suppression de règle |
| Faible usage | Formation insuffisante | 2 sessions + guide + référent par agence |
| Abandon après pilote | Pas de mesure de valeur | Tableau de bord pilote dès le premier jour |

---

## 7. Protocole de validation de l'idée (étape 1.12)

### 7.1 Échantillon cible

| Profil | Nombre | Pourquoi |
|---|---|---|
| Analystes crédit | 4 à 6 | Usage quotidien |
| Responsables d'agence ou engagements | 2 à 3 | Décision et budget |
| Conformité | 1 à 2 | Blocages et preuves |
| Audit interne | 1 à 2 | Rejouabilité |
| DSI / RSSI | 1 à 2 | Faisabilité d'installation |
| Acheteurs / direction | 1 à 2 | Prix et engagement |

**Total** : 10 à 15 entretiens, dans **au moins 3 institutions** (une grande,
une moyenne, un établissement financier ou une IMF).

### 7.2 Guide d'entretien (45 minutes)

1. Décrivez le dernier dossier de crédit que vous avez instruit, de la
   réception à la décision.
2. Combien de temps a-t-il pris ? Qu'est-ce qui a allongé le délai ?
3. Où sont les règles que vous appliquez ? Qui peut les changer ?
4. Comment calculez-vous le taux d'endettement et le TEG ? Avec quel outil ?
5. Comment justifiez-vous un refus à un client ? À un auditeur ?
6. Que se passe-t-il si un dossier repasse en comité ? Que gardez-vous de la
   première décision ?
7. Comment savez-vous, six mois après, si la décision était bonne ?
8. Quels outils utilisez-vous aujourd'hui ? Qu'est-ce qui vous manque ?
9. Que faudrait-il pour que vous acceptiez de changer d'outil ?
10. Qui décide de l'achat, et sur quels critères ?
11. Quel budget annuel serait réaliste pour un outil de ce type ?
12. Qu'est-ce qui vous ferait arrêter le projet ?

### 7.3 Grille de dépouillement

| Thème | Verbatim | Fréquence | Impact | Décision |
|---|---|---|---|---|
| Délai | | | | |
| Hétérogénéité | | | | |
| Preuve / audit | | | | |
| Calcul TEG | | | | |
| PME | | | | |
| Hébergement | | | | |
| Prix | | | | |

### 7.4 Critères de décision (go / no-go)

| Critère | Seuil | Décision si non atteint |
|---|---|---|
| B1 confirmé par ≥ 4 analystes | ≥ 4 / 6 | Repositionner sur la preuve, pas le délai |
| B3 confirmé par ≥ 2 auditeurs | ≥ 2 | Réduire la promesse de rejouabilité |
| B7 accepté par ≥ 4 analystes | ≥ 4 / 6 | Ajouter un score indicatif explicitement non décisionnel |
| B8 : au moins 2 acheteurs citent ≥ 8 M FCFA/an | ≥ 2 | Revoir le modèle économique |
| Au moins 3 institutions acceptent un pilote | ≥ 3 | Ne pas industrialiser, rester en démonstration |

### 7.5 Ce qui compte comme preuve

Un entretien compte s'il est **daté, attribué (fonction, pas nom si
confidentiel), et accompagné de notes**. Une impression générale ne compte
pas. Les citations doivent être conservées dans un fichier de recherche, pas
reconstituées après coup.

---

## 8. Conclusion

Le produit est conçu pour des utilisateurs dont les besoins sont **plausibles
et documentés par les pratiques bancaires**, mais **non confirmés par des
entretiens**. La prochaine action n'est pas de coder : c'est de réaliser les
10 à 15 entretiens du §7 et de mettre à jour ce document avec les résultats.

Tant que cette étape n'est pas faite, le risque principal n'est pas technique
— il est de construire un excellent outil pour un problème mal hiérarchisé.
