# Livrable 6 — Définition du MVP

**Projet** : CreditRisk AI.
**Date** : 6 décembre 2026.
**Étape couverte** : 1.7 — fonctionnalités indispensables à la première version.

---

## 1. Définition retenue

> **Le MVP est la plus petite version qui permet à une banque d'instruire un
> dossier de crédit réel, d'appliquer sa politique approuvée, de faire
> trancher un humain, et de prouver la décision en audit — sans qu'aucune
> donnée ne quitte son périmètre.**

Ce n'est pas une démonstration commerciale. C'est un **pilote en production
limitée**, sur un périmètre de dossiers restreint (une agence, un produit,
un plafond de montant).

### 1.1 Pourquoi ce MVP et pas un autre

| Option de MVP | Verdict |
|---|---|
| Un formulaire de saisie + un score | Rejeté : ne résout pas le problème de preuve, et le score est indéfendable |
| Un tableau de bord de portefeuille | Rejeté : utile, mais ne remplace pas l'instruction |
| Un moteur de scoring statistique | Impossible : aucun historique exploitable |
| **Instruction + règles versionnées + décision tracée + audit** | **Retenu** : c'est le cœur du problème et la partie déjà largement construite |

---

## 2. Périmètre du MVP

### 2.1 Inclus

| Bloc | Contenu minimal |
|---|---|
| **Dossier** | Personne physique et personne morale ; identité, revenus, charges, engagements ; pièces justificatives ; participants |
| **Calculs** | Endettement, reste à vivre, capacité avec stress, TEG/TAEG, plafond d'usure, ratios PM de base |
| **Règles** | Référentiel versionné, approbation par un second rôle, instantané par dossier, codes de refus |
| **Décision** | Délégation, séparation des tâches, décision de comité, motif obligatoire, dérogation plafonnée |
| **Preuve** | Journal chaîné, historique des transitions, export PDF du dossier |
| **Sécurité** | Sessions, verrouillage, MFA, rôles, périmètre d'agence, en-têtes, cookie HttpOnly |
| **Exploitation** | Installation documentée, sauvegarde/restauration testée, supervision de base, `health` |
| **Pilotage** | Tableau de bord, résultats observés, indicateurs de base |

### 2.2 Exclu du MVP

| Exclu | Raison | Horizon |
|---|---|---|
| Modèle statistique de défaut (PD calibrée) | Aucun historique | Après 12–24 mois de données |
| Affichage de PD / LGD / EAD comme mesures | Indéfendable sans calibration | Retiré, pas reporté |
| Connexion core banking synchrone | Complexité et risque projet | V1, en import de fichier d'abord |
| BIC réel (API Creditinfo) | Contrat et coût | V1 |
| Annuaire LDAP/AD | Dépend de la DSI | V1 |
| Portail client, application mobile | Hors problème | V2 |
| Recouvrement, comptabilité, décaissement | Hors périmètre | Jamais |
| Multi-tenant SaaS | Contraintes ARTCI | V2 éventuelle |
| OCR des pièces | Confort, pas preuve | V2 |
| IA générative en production | Transfert de données | Différé |
| Notifications client industrialisées | Non bloquant | V1 |

### 2.3 Le test des trois questions

Pour chaque fonctionnalité, trois questions :

1. **Sans elle, la décision est-elle prouvable ?** Si non → Must.
2. **Sans elle, la banque peut-elle démarrer ?** Si non → Must.
3. **Sans elle, le pilote mesure-t-il quelque chose ?** Si non → Should.

Ce filtre a conduit à exclure l'IA, le score et les intégrations du MVP.

---

## 3. Récits utilisateurs du MVP

| N° | Récit | Critère d'acceptation |
|---|---|---|
| U1 | En tant qu'analyste, je crée un client PP et dépose ses pièces | Dossier créé, pièces visibles avec statut |
| U2 | En tant qu'analyste, je crée un client PM et saisis ses états financiers | Ratios calculés, complétude affichée |
| U3 | En tant qu'analyste, je lance l'analyse et vois les 9 étapes | Chaque étape journalisée, résultat lisible |
| U4 | En tant qu'analyste, je vois pourquoi un dossier est refusé | Règle, seuil, valeur observée, version, date d'approbation |
| U5 | En tant qu'analyste, je demande une dérogation | Motif obligatoire, plafond contrôlé, approbation distincte |
| U6 | En tant que membre du comité, je tranche un dossier | Décision enregistrée, motif obligatoire, auteur tracé |
| U7 | En tant qu'auditeur, je rejoue une décision de mars | Version de règles et instantané disponibles |
| U8 | En tant que conformité, je bloque un dossier sans KYC | Décision impossible tant que le KYC est bloquant |
| U9 | En tant qu'administrateur, je gère les comptes | Création, désactivation, rôle, périmètre |
| U10 | En tant que direction, je consulte les volumes et délais | Tableau de bord cohérent avec les dossiers |

---

## 4. Critères d'acceptation du MVP

Le MVP est accepté si **les douze critères** suivants sont satisfaits et
prouvés.

| N° | Critère | Preuve attendue | État |
|---|---|---|---|
| A1 | Un dossier PP complet peut être instruit de bout en bout | Démonstration + test | **Satisfait** |
| A2 | Un dossier PM complet peut être instruit | Démonstration + test | **Satisfait** |
| A3 | Le TEG est actuariel, frais et assurance inclus | Test de 20 cas vs calcul indépendant | **Partiel** : flux datés à ajouter |
| A4 | Un dossier au-dessus du plafond d'usure est refusé | Test 422/409 | **Satisfait** |
| A5 | Toute décision porte une version de règles et un instantané | Requête base + écran | **Satisfait** |
| A6 | Nul ne peut décider son propre dossier | Test de séparation des tâches | **Satisfait** |
| A7 | Un refus exige un code R01–R14 | Test | **Satisfait** |
| A8 | Le journal d'audit est chaîné et non modifiable par l'application | Test d'intégrité + privilèges | **Satisfait** |
| A9 | MFA active pour les rôles décisionnaires | Test d'enrôlement et de vérification | **Satisfait** |
| A10 | Installation reproductible sur une machine vierge | Procédure exécutée par un tiers | **Partiel** : à refaire sur machine vierge |
| A11 | Sauvegarde et restauration testées | Compte rendu daté | **Partiel** : procédure écrite |
| A12 | Aucune donnée de client réel hors périmètre | Revue de configuration + test | **Satisfait** |

**Lecture** : 8 critères sur 12 sont satisfaits, 4 sont partiels. Le MVP n'est
donc **pas encore accepté** : il manque A3 (flux datés), A10 (installation
tierce), A11 (test de restauration) et la clôture des points de sécurité
F44/F45.

---

## 5. Ce qui doit être ajouté pour passer de « prototype » à « MVP »

| Chantier | Contenu | Effort |
|---|---|---|
| Sécurité | Antivirus pièces, secrets hors code, limitation de débit | 22 j |
| Gouvernance | TEG flux datés, machine à états, matrice de délégation | 22 j |
| Import de fichier | Reprise des dossiers, contrôle, journal | 15 j |
| Recette et documentation | 20 dossiers fictifs, guides, runbook | 13 j |

Total : **environ 72 jours-homme** toutes compétences confondues (détail et
coût dans le livrable 8), soit 8 à 9 semaines à deux personnes.

---

## 6. Scénario de démonstration (20 minutes)

1. **0–2 min** : contexte — une banque, un dossier, une question d'audit.
2. **2–5 min** : création du client PP, dépôt des pièces, pièce expirée
   signalée.
3. **5–9 min** : lancement de l'analyse, 9 étapes, calcul du TEG, contrôle
   d'usure.
4. **9–12 min** : dossier PM, ratios, complétude, concentration clients.
5. **12–15 min** : refus — règle violée, seuil, version, approbateur, code.
6. **15–17 min** : dérogation — motif, plafond, second approbateur.
7. **17–19 min** : audit — rejeu d'une décision antérieure, journal chaîné.
8. **19–20 min** : ce que l'outil refuse de faire (pas de PD inventée, pas
   d'IA décisionnelle).

**Règle de démonstration** : ne jamais montrer un chiffre non calculé. Si une
donnée manque, l'écran doit dire « non disponible », pas « 0 ».

---

## 7. Mesures de succès du MVP

| Indicateur | Cible | Méthode |
|---|---|---|
| Dossiers instruits dans le pilote | ≥ 100 | Extraction base |
| Décisions rejouables | 100 % | Contrôle aléatoire de 20 dossiers |
| Erreurs de calcul bloquantes | 0 | Recette + contrôle indépendant |
| Temps de reconstitution d'une décision | < 10 min | Test avec un auditeur |
| Adoption | ≥ 80 % des analystes formés | Journal de connexion |
| Délai médian | −30 % vs baseline | Mesure avant/après |
| Incidents critiques | 0 | Journal d'incidents |
| Satisfaction analystes | ≥ 3,5 / 5 | Questionnaire à 3 mois |

---

## 8. Après le MVP

| Version | Contenu | Condition de passage |
|---|---|---|
| **V1** | Core banking en import, BIC réel, annuaire LDAP, notifications, états réglementaires | MVP accepté + 3 mois de données |
| **V1.5** | Scoring PM enrichi, alertes de dégradation, workflow multi-agences | V1 stable |
| **V2** | Modèle statistique (si historique), portail client, multi-pays | 2 000–3 000 dossiers dont 100–200 défauts, définition du défaut validée |

**Interdit** : démarrer la V2 avant que la définition du défaut soit écrite et
que le suivi de remboursement soit fiable. Un modèle entraîné sur des
résultats faux est pire qu'aucun modèle.

---

## 9. Risques de livraison du MVP

| Risque | Probabilité | Effet | Mitigation |
|---|---|---|---|
| La banque ne fournit pas sa politique | Moyenne | Élevé | Seuils marqués `draft`, refus en production |
| L'homologation s'allonge | Élevée | Élevé | Démarrer le dossier RSSI à la semaine 1 |
| Le test de restauration échoue | Moyenne | Moyen | Le faire avant le pilote, pas pendant |
| Périmètre qui s'élargit | Élevée | Élevé | Critères A1–A12 contractuels |
| Données de pilote insuffisantes | Moyenne | Moyen | Viser 100 dossiers sur 12 semaines |

---

## 10. Décision

| Question | Réponse |
|---|---|
| Le MVP est-il défini ? | **Oui**, périmètre et critères ci-dessus |
| Est-il construit ? | **À 70 %** : socle livré, 4 critères partiels |
| Peut-il être présenté à une banque ? | **Oui, en démonstration**, pas encore en pilote |
| Que manque-t-il ? | 72 jours-homme et les décisions de la banque |
| Quand peut-il être piloté ? | **6 à 8 semaines après le go**, hors délais d'homologation |
