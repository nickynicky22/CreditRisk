# Livrable 4 — Proposition de valeur

**Projet** : CreditRisk AI.
**Date** : 6 décembre 2026.
**Étape couverte** : 1.5 — ce qui rend l'application utile et différente.

---

## 1. La proposition, en une phrase

> **Pour une banque de l'UEMOA qui doit prouver ses décisions de crédit,
> CreditRisk AI est un poste d'instruction qui transforme un dossier en
> décision explicable, versionnée et rejouable — sans modèle opaque et sans
> sortie de données.**

Version courte pour un entretien :

> « Vos analystes calculent déjà. Le problème, c'est de prouver pourquoi un
> dossier a été refusé il y a deux ans. Nous, on garde la règle, sa version,
> son approbateur et le calcul — et on peut le rejouer. »

---

## 2. Le problème, du point de vue du client

| Situation actuelle | Coût pour la banque |
|---|---|
| Règles dans des notes internes, des tableurs, la mémoire des chefs d'agence | Décisions hétérogènes, contestations, risque de discrimination |
| TEG calculé à la main ou au taux proportionnel | Dossiers usuraires acceptés ou clients solvables refusés |
| Refus motivé par une phrase libre | Refus non défendable, pas de statistique exploitable |
| Journal applicatif modifiable | Aucune preuve en audit |
| Suivi de remboursement saisi par l'analyste | Données de résultat non fiables, futur modèle impossible |
| IA générative testée sur des données réelles | Transfert non autorisé, risque ARTCI |

---

## 3. Les six différenciateurs, avec leur preuve

Chaque affirmation ci-dessous correspond à un mécanisme présent dans le code,
pas à une intention.

| N° | Différenciateur | Ce que ça change | Preuve dans le produit |
|---|---|---|---|
| 1 | **Règles versionnées et approuvées** | On sait quelle règle s'appliquait, qui l'a approuvée et quand | `rule_versions`, approbation par un rôle distinct, contrainte `(rule_code, version)` |
| 2 | **Instantané par dossier** | Un refus de mars 2026 se rejoue avec les règles de mars 2026 | `applied_rule_versions`, `application_rule_snapshots` |
| 3 | **Calcul déterministe, TEG actuariel** | Le contrôle d'usure porte sur le coût réel, frais et assurance inclus | `pricing.py`, refus 422, blocage 409 |
| 4 | **Décision humaine attribuée** | Nul ne tranche son propre dossier, chaque décision a un auteur et un motif | Contrôle d'accès par dossier, séparation des tâches, codes R01–R14 |
| 5 | **Journal chaîné non modifiable** | L'auditeur ne dépend pas de la bonne foi de l'exploitant | Chaînage `previous_hash`/`hash`, privilèges PostgreSQL minimaux |
| 6 | **Aucune IA dans la décision** | L'outil ne peut pas inventer un chiffre ni un motif | `AI_MODE=disabled` par défaut, IA hors chemin de décision, variables interdites contrôlées |

**Ce que ces six points ont en commun** : ils ne rendent pas la décision
meilleure, ils la rendent **défendable**. C'est ce qu'un responsable du
risque achète.

---

## 4. Avant / après

| Tâche | Avant | Après | Gain |
|---|---|---|---|
| Calcul du TEG | Tableur, formule approximative | Calcul actuariel, contrôle du plafond | Moins d'erreurs, conformité démontrable |
| Application des seuils | Note interne, interprétation | Référentiel unique, versionné | Homogénéité entre agences |
| Justification d'un refus | Phrase libre | Code R01–R14 + règle violée + version | Refus opposable et statistiquement exploitable |
| Décision en comité | Dossier reconstitué à la main | Synthèse + règles + historique | Temps de comité réduit |
| Contrôle interne | Reconstitution de mémoire | Rejeu à l'identique | Preuve, pas reconstitution |
| Suivi du portefeuille | Fichier local | Résultats observés, équité, concordance | Base d'un futur modèle |
| Installation | — | Chez la banque, PostgreSQL, pas de cloud imposé | Acceptable par la RSSI |

---

## 5. Bénéfices par rôle

| Rôle | Bénéfice principal | Ce qu'il ne gagne pas |
|---|---|---|
| Analyste | Saisie unique, calcul automatique, refus expliqué | Moins de dossiers à traiter |
| Responsable d'agence | Vision homogène, dérogations tracées | Suppression de son pouvoir discrétionnaire |
| Comité | Dossiers comparables, décision historisée | Une recommandation automatique à suivre |
| Conformité | KYC bloquant, preuves conservées | Un contrôle LBC-FT complet (hors périmètre) |
| Audit | Rejeu, journal chaîné, lecture seule | Un audit de modèle statistique |
| DSI / RSSI | Installation maîtrisée, MFA, SSO, pas de LLM par défaut | Une certification ISO clé en main |
| Direction | Indicateurs, équité, délai | Une prédiction du défaut |

---

## 6. Ce que nous refusons de promettre

Ces refus sont volontaires et doivent être opposés à toute demande
commerciale qui les contredirait.

| Promesse refusée | Pourquoi |
|---|---|
| « Notre IA prédit les défauts » | Aucun historique exploitable, aucun modèle calibré |
| « Score bancaire calibré » | Il n'existe pas de données de marché accessibles |
| « Conformité ARTCI garantie » | La base légale et le récépissé relèvent de la banque |
| « Anonymisé, donc hors périmètre » | Pseudonymisation ≠ anonymisation |
| « Explicable, donc conforme » | L'explicabilité ne remplace pas la validation |
| « Remplace le core banking » | Aucune intégration de décaissement à ce jour |
| « Zéro saisie » | L'import core banking n'est pas encore livré |

Un refus explicite vaut mieux qu'une promesse qui ne survit pas à la première
revue de risque.

---

## 7. Positionnement face aux alternatives

| Alternative | Quand elle est préférable | Pourquoi choisir CreditRisk AI |
|---|---|---|
| Excel | Très petit volume, aucune exigence d'audit | Dès qu'il faut prouver ou homogénéiser |
| Module du core banking | La banque veut une seule suite, budget élevé | Décision plus rapide, pas de changement de core banking |
| EDANE / CREDITFLOW | Besoin d'intégration core banking immédiate | Priorité à la gouvernance des règles et à la rejouabilité |
| SCORE360 | Besoin d'un score PME sur flux transactionnels | L'outil ne vend pas de score, il instruit et prouve |
| Creditinfo | Besoin d'un rapport de solvabilité | Creditinfo reste complémentaire : on peut consommer ses données |
| Neovar / Oze | Besoin d'une plateforme de bout en bout avec IA | Pas d'IA décisionnelle, installation locale, coût maîtrisé |

---

## 8. Ce qui doit être vrai pour tenir la promesse

| Condition | Si elle est fausse |
|---|---|
| La banque fournit sa politique de crédit écrite | L'outil applique des seuils non approuvés : il perd sa valeur |
| Les règles sont approuvées par un second rôle | Le versionnement devient décoratif |
| Le suivi de remboursement est saisi par un rôle dédié | Les résultats observés sont faux |
| L'installation est autorisée par la RSSI | Le projet ne franchit pas l'homologation |
| Le prix est accepté | Pas de pilote |

---

## 9. Message commercial (30 secondes)

> « Aujourd'hui, quand un auditeur vous demande pourquoi ce dossier a été
> refusé en mars, vous reconstruisez. Nous, on garde la règle, sa version,
> son approbateur, le calcul et l'auteur de la décision — et on les rejoue.
> Pas d'IA qui décide, pas de données qui sortent. C'est un outil que votre
> risque peut regarder. »

---

## 10. Indicateurs qui prouveront la valeur

| Indicateur | Mesure | Cible pilote |
|---|---|---|
| Décisions rejouables | % avec version + instantané | 100 % |
| Erreurs de TEG | Écart entre calcul outil et contrôle indépendant | 0 écart > 0,01 point |
| Homogénéité | Écart de décision entre analystes sur 10 dossiers tests | < 10 % |
| Temps de reconstitution | Minutes pour reconstituer une décision | < 10 min |
| Adoption | Analystes actifs / formés | ≥ 80 % à 3 mois |
| Délai | Délai médian dépôt → décision | −30 % |

Sans mesure avant/après, la proposition de valeur reste une opinion. Le
protocole de mesure doit être posé **avant** le pilote.
