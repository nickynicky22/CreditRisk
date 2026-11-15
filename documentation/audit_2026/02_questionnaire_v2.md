# Questionnaire de cadrage — version 2

**Objet** : recueillir auprès d'une banque commerciale ivoirienne les éléments nécessaires pour qu'un outil d'aide à la décision de crédit soit examinable (personnes physiques **et** morales).
**Version 1** : questionnaire de cadrage initial (sections A à I).
**Version 2** : ce document. Il conserve l'architecture de la v1, corrige ses ambiguïtés, remonte trois blocs en priorité et ajoute quatre sections (personnes morales, gouvernance des modèles, sécurité opérationnelle, propriété des données).

**Échelle de priorité**

| Rang | Signification |
|---|---|
| **[P0]** | Sans réponse, il n'est pas possible de construire : on ne sait pas quoi calculer, ni sur quelles données, ni sous quelle contrainte légale. |
| **[P1]** | Nécessaire avant un pilote en environnement réel. |
| **[P2]** | Nécessaire avant une mise en production. |
| **[P3]** | Souhaitable, peut être traité après le pilote. |

**Deux règles de lecture**
1. Une question **[P0]** sans réponse écrite n'est pas « en attente » : elle est un **blocage de projet** à porter au comité de pilotage.
2. Toute réponse doit être **datée et attribuée** (nom, fonction). Une politique de crédit sans date de version n'est pas une politique : c'est une opinion.

---

## 1. Ce qui change par rapport à la v1

### 1.1 Questions qui manquaient (et qui bloquent)

| Sujet absent de la v1 | Pourquoi c'est bloquant | Où c'est traité en v2 |
|---|---|---|
| **Définition du défaut** (impayé de combien de jours) | C'est la variable à expliquer de tout futur modèle. Sans elle, aucun historique n'est exploitable et aucune validation n'est possible. | **E1** |
| **Personnes morales** (états financiers, consolidation, garanties, notation) | Une section entière manquait alors que la cible annoncée couvre les deux clientèles. | **D1 à D12** |
| **Gouvernance des modèles** (validation indépendante, revue périodique, documentation) | Une banque ne peut pas s'appuyer sur un modèle qu'elle n'a pas validé ; c'est une exigence de contrôle interne, indépendamment de tout texte spécifique au scoring. | **F1 à F10** |
| **Base légale du traitement et registre** (qui est responsable de traitement, quel registre, quel récépissé) | Le statut de l'outil change tout : sous-traitant ou responsable conjoint. | **J1 à J8** |
| **Réversibilité et sortie** (récupération des données en fin de contrat) | Sans clause, la banque ne signe pas. Question devenue un point de blocage contractuel, pas un détail. | **I8** |
| **Capacité de la banque à fournir un historique** (profondeur, qualité, volume) | Détermine s'il y a un jour un modèle statistique, ou si l'outil reste à base de règles. | **E2, E3, E4** |
| **Délégation de pouvoir chiffrée** (qui peut approuver jusqu'à quel montant) | Conditionne la machine à états du dossier : sans grille, on ne sait pas quand un dossier doit remonter. | **B3** |
| **Traitement des données sensibles et des incidents** (violation de données : qui notifie, à qui, sous quel délai) | Obligation opérationnelle qui doit être écrite dans le contrat et outillée. | **J6, K6** |
| **Critères de sortie du pilote** en cas d'échec (arrêt, retour arrière) | Un pilote sans clause d'arrêt n'est pas un pilote. | **I9** |

### 1.2 Questions ambiguës de la v1 (reformulées)

| Question v1 | Ce qui n'allait pas | Formulation v2 |
|---|---|---|
| « Quels textes la banque considère-t-elle applicables ? » | Trop ouverte : la réponse sera « le droit en vigueur ». | **H1** demande la **liste datée** des textes et, pour chacun, le responsable qui les applique. |
| « Quelles vérifications LBC-FT sont obligatoires ? » | Mélange vérifications et blocages. | **H2** sépare : ce qui doit être **fait**, ce qui doit **bloquer** l'octroi, et ce qui doit seulement **alerter**. |
| « Consultation des bureaux d'information sur le crédit : quand ? » | Suppose que la consultation existe et est possible. | **H3** demande d'abord **si** la banque y a accès, à quel coût, sous quel format, puis quand. |
| « Critères d'acceptation du pilote » | Aucun indicateur nommé. | **I5** impose trois natures de critères : métier, risque, exploitation — et un seuil chiffré pour chacun. |
| « Niveau de service attendu » | Ne dit pas qui mesure. | **I4** ajoute : qui mesure, avec quel outil, et quelle conséquence en cas de manquement. |
| « Politique de sécurité : MFA, chiffrement, homologation » | Empile des exigences sans dire qui décide. | **K1 à K7** distinguent les exigences **imposées par la banque** de celles **proposées** par le fournisseur. |
| « Quels seuils appliquez-vous ? » (implicite) | Un seuil sans source n'a aucune valeur. | **C2** exige, pour chaque seuil : valeur, source interne (note, politique, comité), date d'approbation. |

### 1.3 Priorités mal calibrées dans la v1

| Élément v1 | Priorité v1 | Priorité v2 | Motif |
|---|---|---|---|
| H1 « interlocuteur conformité » | P1 | **P0** | Sans lui, aucune question juridique n'a de réponse autorisée, et le projet avance sur des hypothèses. |
| H2 LBC-FT / KYC | P2 | **P1** | Conditionne l'ordre des opérations dans le dossier : le KYC précède l'instruction, il ne la suit pas. |
| H6 « obligations d'information du client (refus motivé, TEG) » | P3 | **P1** | Le TEG est déjà produit par le moteur : s'il n'est pas conforme au format attendu (et au plafond d'usure), le document remis au client est faux. Ce n'est pas un sujet de fin de projet. |
| I6 « formation, documentation » | P3 | **P2** | Un outil non expliqué n'est pas utilisé ; un outil utilisé sans être compris est pire que pas d'outil. |
| F (gouvernance des modèles, absente) | — | **P1** | C'est la première question que posera le risque. |

---

## 2. A — Périmètre, objectifs, décision

- **A1 [P0]** Quel problème l'outil doit-il résoudre, en une phrase mesurable ? (« réduire le délai d'instruction de X à Y », « homogénéiser les décisions entre agences », autre.)
- **A2 [P0]** Quel périmètre : consommation aux particuliers, crédit aux entreprises, les deux ? Quels produits exactement (crédit à la consommation, découvert, leasing, crédit d'investissement, escompte) ?
- **A3 [P0]** L'outil **aide** ou **décide** ? Si un agent contredit l'outil, doit-il motiver ? La motivation est-elle conservée ?
- **A4 [P1]** Quels sont les volumes : dossiers par mois, par agence, pics saisonniers ?
- **A5 [P1]** Qui sont les utilisateurs : chargés d'affaires, analystes crédit, comité, contrôle permanent ? Combien par rôle ?
- **A6 [P2]** Quels indicateurs permettront de dire, au bout de six mois, que l'outil a réussi ? (délai, taux d'accord, taux de défaut, coût par dossier)
- **A7 [P2]** Quels sont les outils déjà en place que celui-ci ne doit pas concurrencer (moteur de scoring existant, progiciel de crédit, tableur central) ?

## 3. B — Politique de crédit et délégations

- **B1 [P0]** La politique de crédit en vigueur : référence, date de version, responsable de son approbation. Pouvez-vous en transmettre la version applicable ?
- **B2 [P0]** Quels **critères d'éligibilité** sont bloquants (âge, ancienneté, statut professionnel, incident de paiement, interdiction bancaire) et lesquels sont seulement pondérés ?
- **B3 [P0]** **Grille de délégation** : quel rôle peut approuver jusqu'à quel montant, seul, et à partir de quel montant faut-il un comité ? Cette grille est-elle la même pour les particuliers et les entreprises ?
- **B4 [P0]** Un dossier refusé peut-il être représenté ? Sous quelles conditions, après quel délai, avec quelle trace de la première décision ?
- **B5 [P1]** Quelles **dérogations** sont autorisées (dépassement de taux d'endettement, dépassement de limite) et qui les signe ?
- **B6 [P1]** Quelles sont les règles de **renouvellement** et de **rééchelonnement** d'un crédit, et doivent-elles passer par le même outil ?
- **B7 [P2]** La politique distingue-t-elle des **segments** (salariés, fonctionnaires, commerçants, PME) avec des règles propres ? Lesquelles ?

## 4. C — Données et indicateurs

- **C1 [P0]** Quelles **données** sont disponibles au moment de l'instruction, dans quel système, sous quel format (API, export, saisie manuelle) ?
- **C2 [P0]** Pour **chaque seuil** appliqué aujourd'hui : valeur exacte, unité, source interne (note de service, politique, décision de comité), date d'approbation, et qui peut le modifier.
- **C3 [P0]** Comment le **taux d'endettement** est-il calculé chez vous : quelles charges entrent, quels revenus entrent (net, brut, primes, revenus locatifs, revenus informels), sur quelle période ?
- **C4 [P0]** Comment le **reste à vivre** est-il calculé : forfait par personne à charge ou dépenses réelles ? Quel barème exact ?
- **C5 [P1]** Quels revenus sont acceptés comme **preuve** (bulletin de paie, relevé, attestation employeur, déclaration fiscale) et sur combien de mois ?
- **C6 [P1]** Quels **frais et assurances** entrent dans le coût du crédit, et sous quelle forme (montant fixe, pourcentage, taux d'assurance sur capital initial ou restant dû) ?
- **C7 [P1]** Comment la **stabilité professionnelle** est-elle appréciée (ancienneté, type de contrat, secteur) ? Existe-t-il une grille écrite ?
- **C8 [P2]** Quelles données sont **interdites d'usage** dans la décision (nationalité, quartier, ethnie, religion, état de santé) ? Existe-t-il une liste écrite ?
- **C9 [P2]** Quelle est la qualité des données historiques : taux de complétude, de doublons, de valeurs aberrantes ?

## 5. D — Personnes morales (section nouvelle)

- **D1 [P0]** Quels **segments d'entreprises** sont visés : TPE, PME, grandes entreprises ? Quelle définition (chiffre d'affaires, effectif, total bilan) ?
- **D2 [P0]** Quels **documents financiers** sont exigés à l'instruction : états financiers (bilan, compte de résultat, annexes) sur combien d'exercices ? Liasses fiscales ? Situations intermédiaires ? Déclarations de TVA ?
- **D3 [P0]** Ces documents sont-ils fournis **certifiés** (commissaire aux comptes) ou déclaratifs ? Comment la banque vérifie-t-elle leur fiabilité ?
- **D4 [P0]** Les états financiers sont-ils **consolidés** ou sociaux ? Existe-t-il un groupe, des sociétés liées, des cautions croisées ?
- **D5 [P0]** Quels **ratios** sont regardés aujourd'hui, avec quels seuils : couverture du service de la dette, endettement net, fonds de roulement, besoin en fonds de roulement, autonomie financière, rentabilité ?
- **D6 [P0]** Comment est calculé le **service de la dette** : quelles échéances, sur quelle durée, avec quel taux pour les crédits à taux variable ?
- **D7 [P1]** Comment la **concentration** est-elle appréciée : part du premier client, des cinq premiers, dépendance à un donneur d'ordre, à un secteur, à un pays ?
- **D8 [P1]** Quelles **garanties** sont acceptées pour une entreprise : hypothèque, nantissement de fonds de commerce, nantissement de matériel, caution personnelle du dirigeant, garantie bancaire, assurance-crédit ? Quels **décotes** sont appliqués à la valeur ?
- **D9 [P1]** Comment la **qualité de gestion** est-elle appréciée : ancienneté du dirigeant, qualité de la comptabilité, respect des échéances fiscales et sociales, incidents bancaires ?
- **D10 [P1]** Existe-t-il une **notation interne** des entreprises ? Combien d'échelles, combien de classes, quels critères ? Est-elle utilisée pour la tarification ?
- **D11 [P2]** Quels **secteurs** sont exclus ou limités (liste écrite) ? Existe-t-il une grille de risque sectoriel ?
- **D12 [P2]** Comment les **entreprises saisonnières** (agriculture, commerce saisonnier) sont-elles traitées : différé, échéances adaptées, stress sur le creux d'activité ?

## 6. E — Risque, défaut, historique (section nouvelle)

- **E1 [P0]** **Définition du défaut** retenue par la banque : impayé de combien de jours ? Un découvert dépassé compte-t-il ? Un rééchelonnement est-il un défaut ? Cette définition est-elle écrite et opposable au contrôle ?
- **E2 [P0]** Depuis quand les données de crédit sont-elles **informatisées et fiables** ? Quelle profondeur d'historique est réellement exploitable (pas « archivée » : exploitable) ?
- **E3 [P0]** Quel **volume** : nombre de dossiers octroyés et nombre de défauts observés sur les trois dernières années ?
- **E4 [P0]** L'historique contient-il les **décisions refusées** ? Sans elles, tout modèle est biaisé par sélection.
- **E5 [P1]** Comment le **recouvrement** est-il suivi, et à quelle fréquence les statuts sont-ils mis à jour ? (Données de suivi = futurs résultats observés.)
- **E6 [P1]** Les **provisions** et la classification des créances suivent-elles une règle interne écrite ? Laquelle ?
- **E7 [P2]** Existe-t-il des **pertes** documentées (LGD observée), ou seulement des défauts (PD) ?

## 7. F — Gouvernance des modèles (section nouvelle)

- **F1 [P0]** Existe-t-il une **procédure de validation des modèles** ? Qui valide : risque, audit interne, comité des risques, validation indépendante ?
- **F2 [P0]** Quel **comité** approuve un nouveau modèle ou un changement de seuil, et à quelle fréquence se réunit-il ?
- **F3 [P0]** Un modèle **non validé** peut-il être utilisé en production ? Sous quelles conditions (pilote, mode ombre, plafond de montant) ?
- **F4 [P1]** Quelles **preuves** de validation sont exigées : document de développement, jeu de validation, test de stabilité, analyse des variables, revue des exclusions ?
- **F5 [P1]** À quelle **fréquence** un modèle doit-il être revu : annuelle, semestrielle, après incident ?
- **F6 [P1]** Qui peut **modifier un seuil** en production, avec quelle double validation et quelle trace ?
- **F7 [P1]** Comment la banque exige-t-elle qu'une décision puisse être **rejouée** à l'identique, avec les règles de l'époque ?
- **F8 [P2]** Quelles sont les attentes en matière d'**explicabilité** : un refus doit-il être justifié au client, et sous quelle forme ?
- **F9 [P2]** Un **biais** (âge, sexe, région, nationalité) doit-il être mesuré ? Selon quelle méthode, avec quel seuil d'alerte ?
- **F10 [P2]** La banque exige-t-elle que l'outil soit **auditable par un tiers** (accès au code, à la documentation, aux journaux) ?

## 8. G — Sécurité des systèmes d'information

- **G1 [P0]** Qui est **responsable de la sécurité des systèmes d'information** côté banque, et quel est son rôle dans la validation de l'outil ?
- **G2 [P0]** L'outil peut-il être **hébergé hors de la banque** ? Dans quel pays ? Quelles exigences de localisation des données ?
- **G3 [P0]** **Authentification** : annuaire d'entreprise (LDAP/Active Directory) obligatoire ? MFA exigée ? Quelle politique de mot de passe, de session, de révocation ?
- **G4 [P0]** **Chiffrement** : en transit (TLS, quelle version), au repos (disque, base, sauvegardes) ? Qui détient les clés ?
- **G5 [P1]** **Homologation** : quel processus de mise en service (dossier, comité, tests d'intrusion) ? Qui signe ?
- **G6 [P1]** **Tests d'intrusion** : par qui (interne, prestataire agréé), à quelle fréquence, avec quel périmètre, et quel délai de correction des vulnérabilités critiques ?
- **G7 [P2]** Journalisation : quelles exigences de piste d'audit, quelle durée de conservation, quel raccordement à la supervision de sécurité (SIEM) ?
- **G8 [P2]** Sauvegarde et continuité : quelle perte de données maximale (RPO) et quel délai de reprise (RTO) ? Site de secours ? Tests de restauration à quelle fréquence ?
- **G9 [P3]** Environnements (développement, test, préproduction, production) : quelles règles d'accès aux données, qui déploie, quelle procédure de changement ?
- **G10 [P3]** Gestion des vulnérabilités et des correctifs : délais imposés, exigences sur les composants open source, politique de fin de support.

## 9. H — Conformité et reporting

- **H1 [P0]** Interlocuteur Conformité et Juridique : nom, fonction. **Liste datée des textes** que la banque considère applicables à un outil d'aide à l'octroi de crédit, et responsable de leur application.
- **H2 [P1]** LBC-FT et connaissance du client : quelles vérifications sont **obligatoires avant** octroi (identité, origine des fonds, PPE, listes de sanctions) ? Lesquelles doivent **bloquer** l'octroi, lesquelles doivent seulement **alerter** ?
- **H3 [P1]** Bureaux d'information sur le crédit / centrale des risques : la banque y a-t-elle accès ? Sous quel format, à quel coût, avec quelle obligation de consultation et de déclaration ? Les résultats doivent-ils être conservés dans le dossier ?
- **H4 [P2]** Reporting interne et réglementaire alimenté par les dossiers : quels états, à quelle fréquence, sous quel format ?
- **H5 [P2]** Audit interne et contrôle permanent : quelles preuves exigent-ils (piste d'audit, rejeu d'une décision, séparation des tâches) ? À quelle fréquence contrôlent-ils ?
- **H6 [P1]** Obligations d'information du client : refus motivé, remise du TEG, mentions obligatoires. Quel contenu exact, en quelle langue, sur quel support ?
- **H7 [P2]** Recours à un prestataire externe pour un outil de ce type : procédure interne de sélection, information ou approbation de l'autorité de supervision, clauses contractuelles imposées.

## 10. I — Exploitation, contrat, calendrier

- **I1 [P0]** Cadre contractuel : accord de confidentialité, objet (pilote ou démonstration), propriété intellectuelle, **qui est responsable des décisions** prises avec l'outil.
- **I2 [P1]** Qui finance l'hébergement, l'usage d'un modèle externe, les audits de sécurité et la validation des modèles ?
- **I3 [P2]** Intégrations attendues (système central, gestion documentaire, annuaire, messagerie) : standards d'interface, contraintes réseau, fenêtres de maintenance.
- **I4 [P2]** Niveau de service : disponibilité, plages horaires, support, délai de correction — **mesurés par qui, avec quel outil, et quelle conséquence en cas de manquement** ?
- **I5 [P1]** Critères d'acceptation du pilote : trois natures au minimum — **métier** (délai d'instruction, taux d'accord), **risque** (taux de défaut comparé au témoin), **exploitation** (disponibilité, incidents). Un seuil chiffré pour chacun.
- **I6 [P2]** Formation, documentation, accompagnement du changement : qui est formé, combien de temps, avec quel support ?
- **I7 [P3]** Assurance et responsabilité en cas d'erreur de l'outil.
- **I8 [P1]** **Réversibilité** : en fin de contrat, comment la banque récupère ses données (format, délai, exhaustivité) et obtient la preuve de leur destruction ?
- **I9 [P1]** **Clause d'arrêt** du pilote : à quels signaux arrête-t-on, qui décide, comment revient-on au processus manuel ?

## 11. J — Protection des données (section nouvelle)

- **J1 [P0]** Qui est **responsable de traitement** pour les données du dossier de crédit : la banque seule, ou l'outil est-il responsable conjoint ? Quel rôle contractuel est proposé au fournisseur (sous-traitant) ?
- **J2 [P0]** La banque est-elle **déclarante** auprès de l'ARTCI ? Peut-elle fournir le récépissé ou l'autorisation couvrant ce traitement, et sa date ?
- **J3 [P0]** Ce traitement relève-t-il, selon vous, d'une **déclaration** ou d'une **autorisation** ? Sur quelle base légale ?
- **J4 [P0]** Un **transfert hors de Côte d'Ivoire** (appel à un modèle externe, hébergement à l'étranger) est-il envisageable ? Sous quelles conditions internes, et faut-il une autorisation préalable ?
- **J5 [P1]** **Durées de conservation** applicables aux dossiers de crédit, aux pièces justificatives, aux journaux d'audit et aux données de suivi. Que doit faire l'outil à l'expiration : supprimer, anonymiser, archiver ?
- **J6 [P1]** **Violation de données** : qui notifie, à qui, dans quel délai, avec quel contenu ? Quel rôle pour le fournisseur ?
- **J7 [P1]** **Droits des personnes** (accès, rectification, opposition) : qui traite les demandes, dans quel délai, avec quel outil ?
- **J8 [P2]** **Minimisation** : quelles données sont réellement nécessaires ? La banque accepterait-elle de ne pas transmettre certaines données à l'outil (numéro de compte, adresse exacte, pièce d'identité scannée) ?

## 12. K — Sécurité opérationnelle et incidents

- **K1 [P1]** Qui, côté banque, peut **arrêter** l'outil en cas d'incident, et selon quelle procédure ?
- **K2 [P1]** Quel **mode dégradé** est acceptable : retour au tableur, à la procédure papier, à un calcul manuel ? Qui l'autorise ?
- **K3 [P1]** Quels **incidents** doivent être déclarés à la banque, dans quel délai (incident de sécurité, indisponibilité, erreur de calcul, écart de décision) ?
- **K4 [P2]** Comment les **journaux** de l'outil sont-ils transmis à la banque, à quelle fréquence, sous quel format ?
- **K5 [P2]** Qui **administre** l'outil (comptes, rôles, paramètres) : la banque ou le fournisseur ? Avec quelle séparation des tâches ?
- **K6 [P2]** Un **audit** de la banque ou de son superviseur peut-il être réalisé chez le fournisseur ? Avec quel préavis et quel périmètre ?

## 13. L — Documents à transmettre

Par ordre d'utilité décroissante. Les quatre premiers sont **bloquants**.

1. Politique de crédit en vigueur, **datée et versionnée**, avec son historique.
2. Grille de délégation de pouvoir (montants par rôle, particuliers et entreprises).
3. Fiches produits : conditions, tarifs, barèmes, frais, assurances, **mode de calcul du TEG**.
4. Procédure d'instruction d'un dossier, du dépôt à la décision.
5. Définition écrite du défaut et règles de classification/provisionnement.
6. Liste des justificatifs exigés par segment (particuliers et entreprises).
7. Modèles d'états financiers ou liasses exigés des entreprises.
8. Grille de notation interne des entreprises, si elle existe.
9. Politique de sécurité des systèmes d'information et politique de protection des données.
10. Procédure de validation des modèles et grille de comité, si elles existent.
11. Description des données et des systèmes accessibles (schéma, dictionnaire, extrait anonymisé).
12. Récépissé ou autorisation ARTCI couvrant le traitement.
13. Dix à vingt **dossiers fictifs** avec la décision attendue, pour la recette.

## 14. Ce que ce questionnaire ne demande pas

- Aucune donnée de client réel.
- Aucun accès aux systèmes de la banque à ce stade.
- Aucun engagement de mise en production : toute mise en service reste soumise à l'approbation écrite des responsables habilités.

---

## 15. Comment utiliser ce questionnaire

1. **Envoyer les sections A à F en premier.** Ce sont elles qui déterminent si un outil est seulement possible. Une réponse incomplète sur E1 (défaut), C2 (seuils) ou B3 (délégations) doit être signalée par écrit comme bloquante, pas contournée par des hypothèses internes.
2. **Ne jamais remplir une case vide par une valeur « raisonnable ».** Une hypothèse non signalée devient une erreur en production. Toute valeur proposée par le fournisseur doit porter la mention **[Hypothèse — à valider]** et être tracée dans le dossier de conformité.
3. **Faire dater chaque réponse.** Une réponse du 12 novembre 2026 n'a pas la même valeur qu'une réponse « de mémoire ».
4. **Conserver les réponses comme des exigences contractuelles.** La politique de crédit fournie devient l'annexe du contrat : c'est ce qui protège les deux parties en cas de désaccord sur une décision.
