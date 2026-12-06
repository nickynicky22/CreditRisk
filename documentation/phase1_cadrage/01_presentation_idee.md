# Livrable 1 — Document de présentation de l'idée

**Projet** : CreditRisk AI — instruction du risque de crédit, traçable et
rejouable, pour les banques et établissements financiers de l'UEMOA.
**Version** : 1.0 — 6 décembre 2026.
**Étapes couvertes** : 1.1 problème, 1.2 cible, 1.5 proposition de valeur,
1.6 objectifs, 1.10 modèle économique (résumé).

---

## 1. Fiche synthétique

| Élément | Réponse |
|---|---|
| **Nom** | CreditRisk AI |
| **Nature** | Logiciel d'instruction et d'aide à la décision de crédit, installable chez la banque |
| **Clients** | Banques commerciales, établissements financiers à caractère bancaire, IMF structurées de l'UEMOA |
| **Utilisateurs** | Analystes crédit, comité de crédit, conformité, audit interne, direction des engagements |
| **Problème** | Le dossier de crédit est instruit sur des règles non écrites, dans des tableurs, sans preuve rejouable de la décision |
| **Solution** | Un dossier unique, des calculs déterministes, des règles versionnées et approuvées, une décision humaine tracée, un suivi des résultats observés |
| **Ce que ce n'est pas** | Ni un modèle de scoring statistique, ni un LLM qui décide, ni un core banking |
| **État** | Prototype avancé et testé (317 tests), non encore validé par une banque |
| **Modèle économique** | Licence annuelle par établissement + mise en œuvre ; trois scénarios à valider (livrable 8) |

---

## 2. Étape 1.1 — Le problème

### 2.1 Le problème réel

Dans une banque de l'UEMOA, l'instruction d'un crédit engage trois choses
différentes, souvent confondues :

1. **un calcul** (endettement, reste à vivre, coût effectif du crédit, ratios
   d'entreprise) ;
2. **une politique** (seuils, exceptions, délégations, interdictions) ;
3. **une décision** (un humain, à un niveau de délégation donné, qui assume).

Aujourd'hui, ces trois plans vivent dans le même tableur, ou dans la tête de
l'analyste. Conséquences observables :

| Symptôme | Cause | Effet |
|---|---|---|
| Deux analystes traitent le même dossier différemment | Seuils non écrits ou non datés | Décisions inéquitables, contestables |
| Un refus ne peut pas être expliqué deux ans plus tard | Pas de version de règles ni d'instantané par dossier | Rejet en contrôle interne et en audit |
| Le taux effectif global est mal calculé | Frais et assurance exclus, ou taux proportionnel au lieu d'actuariel | Dossier usuraire accepté, ou client solvable refusé |
| Les pertes ne sont pas expliquées | Aucun suivi fiable des résultats observés | Impossible de calibrer un futur modèle |
| Le délai d'instruction est long | Saisie multiple, pièces manquantes, allers-retours | Coût par dossier élevé, abandon du client |

### 2.2 Formulation du problème

> **Les banques de l'UEMOA ne manquent pas de règles de crédit : elles
> manquent d'un endroit où ces règles s'appliquent de façon identique, se
> prouvent pièce par pièce et se rejouent à l'identique — y compris après
> changement de politique.**

C'est un problème de **preuve et de cohérence**, pas un problème
d'intelligence artificielle. C'est ce qui rend le produit défendable : il ne
promet pas de mieux prédire, il promet de mieux démontrer.

### 2.3 Ce qui a changé dans l'environnement (2025–2026)

- Le plafond d'usure des banques de l'UMOA est passé à **14 % l'an** (24 %
  pour les SFD), avec une entrée en vigueur annoncée au 1er juin 2026 —
  date à confirmer par la note de service de la banque. Un contrôle qui
  porte sur le taux nominal au lieu du taux effectif devient un risque
  réglementaire direct.
- Le **Bureau d'Information sur le Crédit** (BIC, opéré par Creditinfo West
  Africa) est devenu une infrastructure de place : 248 établissements
  participants sur 284 au 31 décembre 2025. Les banques disposent donc de
  données externes, mais doivent les intégrer dans un dossier traçable.
- La digitalisation des banques ivoiriennes s'accélère : 33 établissements
  de crédit, 37,1 % de bancarisation stricte en 2025, un marché du crédit de
  plus de 13 000 milliards FCFA en Côte d'Ivoire (2024).

---

## 3. Étape 1.2 — La cible

### 3.1 Clients (qui paie)

| Segment | Taille UEMOA (fin 2025) | Pourquoi il achète |
|---|---|---|
| Banques commerciales de Côte d'Ivoire | 29 banques | Volume, contrôle interne, exigences du superviseur |
| Établissements financiers à caractère bancaire | 4 en Côte d'Ivoire, 25 dans l'UEMOA | Crédit à la consommation, leasing, affacturage |
| IMF / SFD structurés | 97 IMF déclarent au BIC | Montée en exigence, besoin de traçabilité |
| Groupes bancaires régionaux | 35 groupes, 81 % des actifs | Mutualisation d'un outil sur plusieurs filiales |

**Cible prioritaire** : une banque commerciale de taille moyenne en Côte
d'Ivoire (5 à 20 agences), qui instruit du crédit à la consommation et du
crédit aux PME, et qui n'a pas de moteur de décision industrialisé.

### 3.2 Utilisateurs (qui utilise)

| Rôle | Ce qu'il attend | Ce qu'il craint |
|---|---|---|
| Analyste crédit | Saisir une fois, calculer juste, savoir quoi demander | Un outil qui ajoute de la saisie sans retirer de travail |
| Responsable d'agence / engagements | Homogénéité entre agences, délais | Perdre la main sur les exceptions |
| Comité de crédit | Un dossier synthétique, des règles explicites | Une « boîte noire » qui suggère sans expliquer |
| Conformité / LBC-FT | KYC bloquant, preuve de vérification | Des données personnelles dispersées |
| Audit interne | Rejouer une décision, voir qui a décidé et à quel titre | Un journal modifiable |
| DSI / RSSI | Installation maîtrisée, pas de sortie de données | Un cloud non autorisé, des secrets en clair |
| Direction | Délai, taux d'accord, qualité du portefeuille | Un projet qui ne produit pas de chiffres |

Détail des besoins, parcours et objections : livrable 3
(`03_analyse_utilisateurs.md`).

---

## 4. La solution

### 4.1 Ce que fait l'application

```
Client (PP/PM) ─▶ Dossier ─▶ Moteur en 9 étapes ─▶ Décision humaine ─▶ Suivi
   identité         pièces      KYC, fraude, BIC,       délégation,        résultats
   revenus          garanties   revenus, capacité,      séparation          observés
   engagements      règles      scoring, garanties,     des tâches         équité
                               politique, décision
```

1. **Constituer le dossier** : personne physique ou morale, identité, ménage,
   emploi, revenus, charges, engagements, actifs, pièces justificatives.
2. **Calculer** : endettement, reste à vivre, capacité de remboursement avec
   scénarios de stress, TEG/TAEG actuariel, analyse financière des entreprises.
3. **Appliquer la politique** : règles lues dans un référentiel versionné,
   approuvées par un second rôle, avec un instantané figé par dossier.
4. **Décider** : l'humain tranche, dans sa délégation, jamais son propre
   dossier ; motif de refus obligatoire (R01–R14) ; dérogations plafonnées.
5. **Prouver** : journal d'audit chaîné, version de règles appliquée,
   historique des transitions, export PDF/XLSX.
6. **Suivre** : résultats observés, concordance analyste/outil, équité par
   segment, rejeu du jeu de recette.

### 4.2 Les trois règles de conception

1. **Aucune décision par un composant non versionné.** L'IA, si elle est
   activée, rédige ; elle ne décide pas et ne produit aucun chiffre.
2. **Tout calcul est déterministe et rejouable.** Mêmes entrées, même
   version de règles, même résultat au centime.
3. **Toute écriture est attribuée.** Aucune ligne métier sans auteur ni
   horodatage.

### 4.3 Ce que le produit refuse de faire

- Afficher une « probabilité de défaut » ou une « perte attendue » sans
  modèle calibré sur un historique observé.
- Produire une note globale d'entreprise à partir de ratios pondérés
  inventés.
- Laisser un administrateur technique décider d'un crédit.
- Envoyer des données de client réel à un fournisseur de modèle de langage.

Ces refus sont des arguments de vente auprès d'un responsable du risque, pas
des limites cachées.

---

## 5. Étape 1.5 — Proposition de valeur (résumé)

> **Pour une banque de l'UEMOA qui doit prouver ses décisions de crédit,
> CreditRisk AI est un poste d'instruction qui transforme un dossier en
> décision explicable, versionnée et rejouable — sans modèle opaque et sans
> sortie de données.**

Trois promesses mesurables :

| Promesse | Preuve attendue | Mesure |
|---|---|---|
| **Cohérence** | Une même règle donne le même résultat pour tous les analystes | Écart de décision entre analystes sur un jeu de dossiers tests |
| **Preuve** | Toute décision se rejoue avec les règles de l'époque | 100 % des décisions avec version de règles + instantané |
| **Délai** | Moins d'allers-retours et de ressaisie | Délai médian de décision avant/après |

Détail, avantages par rôle et objections : livrable 4
(`04_proposition_valeur.md`).

---

## 6. Étape 1.6 — Objectifs

### 6.1 Objectifs produit (12 mois après le premier pilote)

| Objectif | Indicateur | Cible | Point de départ |
|---|---|---|---|
| Décisions traçables | % de décisions avec version de règles et auteur | 100 % | 100 % dans le prototype |
| Délai d'instruction | Délai médian dépôt → décision | −30 % | À mesurer chez la banque |
| Qualité de dossier | % de dossiers complets à la première soumission | ≥ 80 % | À mesurer |
| Contestation interne | % de décisions non expliquables en audit | 0 | Non mesuré |
| Adoption | Analystes actifs / analystes formés | ≥ 80 % à 3 mois | 0 |

### 6.2 Objectifs commerciaux (hypothèses à valider)

| Objectif | Cible à 18 mois | Statut |
|---|---|---|
| Pilotes signés | 2 | **[Hypothèse]** |
| Clients en production | 1 à 2 | **[Hypothèse]** |
| Revenu récurrent annuel | 20–40 M FCFA | **[Hypothèse]**, voir livrable 8 |
| Point d'équilibre | 3 clients | **[Hypothèse]** |

### 6.3 Objectifs de conformité

- Aucune donnée de client réel hors du périmètre autorisé.
- Plafond d'usure contrôlé sur le TAEG, avec pièce justificative du taux.
- Journal d'audit non modifiable et exportable.
- Dossier de traitement documenté (registre, base légale, durée).

---

## 7. Étape 1.10 — Modèle économique (résumé)

Trois options, détaillées et chiffrées dans le livrable 8 :

| Modèle | Principe | Avantage | Risque |
|---|---|---|---|
| **Licence annuelle + mise en œuvre** (recommandé) | 10–20 M FCFA/an par établissement + 3–8 M FCFA de mise en œuvre | Revenu prévisible, adapté aux banques | Cycle de vente long |
| **Abonnement par utilisateur** | 40 000–80 000 FCFA/utilisateur/mois | Démarrage plus facile | Plafonné par le nombre d'analystes |
| **À l'usage** | 1 500–3 000 FCFA par dossier instruit | Aligné sur la valeur | Volume difficile à prévoir, contrôle budgétaire bancaire |

**Recommandation** : licence annuelle avec palier pilote, car une banque
achète une responsabilité et un contrôle, pas des clics. Les montants sont
des **[Hypothèses]** à confronter à trois acheteurs avant tout engagement.

---

## 8. État d'avancement au 6 décembre 2026

| Élément | Réalité vérifiée |
|---|---|
| Backend | FastAPI, SQLAlchemy, PostgreSQL, Alembic (14 révisions) |
| Modèle de données | 76 tables |
| Moteur de décision | 9 étapes journalisées (KYC, fraude, BIC, revenus/charges, capacité, scoring, garanties, politique, décision) |
| Tests | 317 tests pytest, schéma isolé `creditrisk_test`, sortie 0 |
| Sécurité | sessions serveur, verrouillage de connexion, politique de mot de passe, MFA TOTP, SSO, périmètre d'agence, en-têtes HTTP |
| Gouvernance | versions de règles approuvées par un second rôle, instantané par dossier, dérogations plafonnées, journal chaîné |
| Reporting | tableau de bord, états mensuels PDF/XLSX, export client, rapport de dossier |
| Suivi | résultats observés, équité, rejeu de recette, contrôle des variables interdites |
| Interface | React/Vite, 11 pages, 11 rôles applicatifs |
| IA | hors chemin de décision, désactivée par défaut, interdite sur données réelles |
| Limites | bureau de crédit simulé, PD/LGD/EAD non calibrées, pas de core banking connecté |

Ce qui reste avant un pilote défendable est estimé à **2 à 3 mois** dans
`documentation/audit_2026/04_architecture_cible.md` §12, et chiffré dans le
livrable 8.

---

## 9. Hypothèses structurantes à valider

| N° | Hypothèse | Conséquence si fausse | Comment la tester |
|---|---|---|---|
| H1 | Les banques acceptent un outil installé chez elles plutôt qu'un SaaS | Modèle d'hébergement et coûts à revoir | 3 entretiens DSI/RSSI |
| H2 | Le contrôle interne exige réellement la rejouabilité | Une partie de la valeur s'effondre | Question F7 du questionnaire v2 |
| H3 | Le délai d'instruction est un irritant assez fort pour payer | Argument commercial principal fragilisé | Mesure du délai chez 2 prospects |
| H4 | Une licence de 10–20 M FCFA/an est acceptable | Modèle économique à revoir | Test de prix auprès de 3 acheteurs |
| H5 | Les seuils seront fournis par la banque | L'outil reste une démonstration | Livraison de la politique de crédit |

---

## 10. Décision demandée à l'issue de ce document

| Décision | Options | Recommandation |
|---|---|---|
| Poursuivre vers un pilote | oui / non / attendre | **Oui, sous condition** des validations H1–H5 |
| Périmètre du pilote | PP seule / PP + PM / tout | **PP + PM en instruction, PM en analyse financière limitée** |
| Hébergement | chez la banque / cloud local / cloud étranger | **chez la banque ou centre de données ivoirien** |
| IA | dans la décision / hors décision / aucune | **hors décision, désactivée par défaut** |

Tant que les hypothèses H1 à H5 ne sont pas testées, le projet reste un
**produit techniquement prêt, commercialement non validé**.
