# Mission 3 — Critique des réponses de la banque fictive « BFCI »

## 0. Avertissement de méthode — à lire avant le reste

**Les réponses BFCI ne m'ont pas été transmises.** Le dossier de travail ne contient que trois fichiers de documentation (un document de lancement, un dictionnaire de données, un script de droits PostgreSQL) et le code. Aucun fichier ne mentionne BFCI. Le questionnaire v1 n'est connu que par les sections G, H, I et 12–13 citées dans votre demande ; les sections A à F ne sont pas disponibles.

Je ne vais donc **pas inventer une critique de réponses que je n'ai pas lues** : ce serait exactement le défaut que vous me demandez de corriger. Ce document fournit :

1. la **grille d'examen** qui sera appliquée aux réponses, famille par famille (§2) ;
2. les **signaux d'alerte** à rechercher, avec, quand c'est possible, un ordre de grandeur sourcé et, sinon, une **hypothèse explicitement étiquetée** (§3) ;
3. les **contrôles de cohérence interne** qui ne demandent aucune source externe, seulement de l'arithmétique et de la logique (§4) ;
4. un **tableau à remplir** dès que les réponses seront disponibles (§5).

**Statut de BFCI, rappelé sans ambiguïté** : [Fictif]. Les réponses BFCI sont un **scénario de test**, jamais une source, jamais une preuve, jamais une référence opposable. Un chiffre BFCI cité dans un document remis à une banque réelle est une faute professionnelle. Le seul usage légitime est de **tester la robustesse du questionnaire et de l'outil** : si l'outil accepte les valeurs BFCI sans broncher, c'est l'outil qui a un problème.

---

## 1. Ce qu'une critique utile doit contenir

Une critique de réponses de cadrage ne sert à rien si elle se contente de dire « c'est invraisemblable ». Elle doit produire trois choses :

| Niveau | Question posée | Conséquence |
|---|---|---|
| **Cohérence interne** | Les réponses se contredisent-elles entre elles ? | Une contradiction détectée ici est **certaine** : elle ne dépend d'aucune source externe. C'est la critique la plus solide, et la seule que je peux faire sans les réponses. |
| **Vraisemblance externe** | La valeur est-elle hors des pratiques observables ? | Une invraisemblance est un **signal**, pas une preuve. Elle se traite par une question de relance, pas par une correction d'office. |
| **Utilisabilité** | La réponse permet-elle de construire quelque chose ? | Une réponse vraie mais inutilisable (seuil « selon le cas », grille « variable ») bloque autant qu'une absence de réponse. |

---

## 2. Grille d'examen (à appliquer aux réponses)

### 2.1 Famille « seuils et indicateurs »

- Chaque seuil est-il **chiffré**, avec **unité** (ratio, pourcentage, FCFA), **périmètre** (particulier / entreprise), **source interne** et **date d'approbation** ?
- Les unités sont-elles cohérentes entre elles ? Un ratio de 0,33 et un ratio de 33 dans la même réponse signalent une confusion d'unité — la cause d'erreur la plus fréquente dans les moteurs de règles.
- Un seuil « maximum » est-il exprimé comme un plafond (≤) ou comme une cible (=) ?
- Le taux d'endettement est-il calculé sur le **revenu net** ou **brut** ? Sur les **charges réelles** ou **forfaitaires** ? Les deux définitions donnent des écarts de plusieurs points : sans cette précision, la comparaison avec un seuil n'a aucun sens.

### 2.2 Famille « produits, frais, TEG »

- Les frais sont-ils exprimés en **montant** ou en **pourcentage du capital** ? Les deux existent ; laquelle s'applique ?
- L'assurance est-elle calculée sur le **capital initial** ou le **capital restant dû** ? L'écart sur un crédit de 24 mois est significatif.
- Le TEG annoncé est-il **actuariel** (taux effectif) ou **proportionnel** (taux × 12) ? Un TEG proportionnel sous-estime le coût réel et fait passer un dossier au-dessus du plafond d'usure pour conforme. **[Vérifié : c'est l'erreur corrigée dans le code, cf. mission 1 §3.]**
- Le plafond d'usure appliqué est-il bien **14 %** (banque) et non 24 % (SFD) ? **[Vérifié.]** Une réponse BFCI qui applique 24 % à une banque est un signal fort : soit la banque est un établissement financier, soit la réponse est fausse.

### 2.3 Famille « délégations et gouvernance »

- La grille de délégation couvre-t-elle **tous** les cas : montant, type de produit, note de risque, dérogation ? Une grille qui ne traite que le montant laisse la majorité des dossiers sans règle.
- Le cumul des rôles est-il décrit ? Si la même personne saisit, analyse et décide, la réponse au questionnaire contredit la séparation des tâches annoncée ailleurs.
- Qui approuve un **changement de seuil** ? Si la réponse est « l'informatique » ou « le chef de projet », la gouvernance des modèles n'existe pas.

### 2.4 Famille « données et historique »

- La profondeur d'historique annoncée est-elle **exploitable** (données de qualité, champs renseignés) ou seulement **archivée** ?
- Les **refus** sont-ils conservés ? Une réponse « nous ne gardons pas les refus » signifie : aucun modèle statistique n'est possible sans biais de sélection. C'est une information capitale, souvent passée sous silence.
- La définition du défaut est-elle **unique** ? Si le recouvrement, le risque et la comptabilité en ont trois différentes, aucun modèle ne pourra être calibré.

### 2.5 Famille « conformité et données personnelles »

- La banque cite-t-elle un **récépissé ARTCI** daté, ou seulement « nous sommes en règle » ?
- Le **transfert hors de Côte d'Ivoire** est-il identifié comme un sujet (art. 26 de la loi n°2013-450) ou ignoré ? Une réponse qui ne mentionne jamais le transfert alors que l'outil appelle un modèle externe est une lacune de conformité, pas un détail.
- Un **responsable de traitement** est-il nommé ? Sans lui, aucune clause de sous-traitance n'est signable.

---

## 3. Signaux d'alerte et ordres de grandeur

Les valeurs ci-dessous servent **uniquement** à repérer une réponse aberrante. Elles ne remplacent pas la politique de la banque.

| Sujet | Ce qui doit faire poser une question de relance | Ancrage |
|---|---|---|
| Plafond d'usure appliqué | 24 % appliqué à une banque ; absence de plafond ; plafond « négocié » | **14 % banques / 24 % SFD [Vérifié]** |
| Taux d'endettement maximum | Seuil > 50 % sans justification ; seuil exprimé en FCFA | **[Hypothèse]** pratiques observées autour de 30–40 % pour un crédit à la consommation ; aucune source publique ne permet de l'affirmer pour l'UMOA |
| Reste à vivre | Absence totale de plancher ; forfait identique quelle que soit la taille du ménage | **[Hypothèse]** — le barème est interne à chaque banque |
| Taux nominal proposé | Taux nominal > plafond d'usure alors que le TEG serait « conforme » : incohérence arithmétique | **[Vérifié]** : le TEG est toujours ≥ au taux nominal hors frais nuls |
| Durée maximale | Durée de consommation > 60 mois sans garantie ; durée « illimitée » | **[Hypothèse]** |
| Frais de dossier | Frais > 5 % du capital sans mention dans le TEG | **[Hypothèse]** |
| Défaut | Défaut défini à 30 jours, ou à 180 jours, sans justification écrite | **[À confirmer]** : la définition UMOA (souvent 90 jours) n'a pas été vérifiée sur texte primaire dans cette mission |
| Délai d'instruction | « Instantané » pour un crédit aux entreprises ; « 3 semaines » pour une consommation | **[Hypothèse]** |
| Taux de défaut du portefeuille | 0 % (invraisemblable), ou > 20 % sur une consommation saine | **[Hypothèse]** |
| Nombre de dossiers | Volume annoncé incompatible avec le nombre d'agences ou d'analystes annoncé | contrôle arithmétique |
| MFA / annuaire | « Pas nécessaire pour un outil interne » | signal de maturité sécurité |
| Conservation | « Indéfiniment » | **[À confirmer]** — aucune durée ivoirienne « crédit » confirmée |
| Transfert de données | « Aucun problème, c'est du cloud » | **contredit l'art. 26 de la loi n°2013-450 [Vérifié — principe]** |

---

## 4. Contrôles de cohérence interne (sans aucune source externe)

Ces contrôles sont **décisifs** : ils ne dépendent d'aucune référence et ne peuvent pas être contestés. Ils doivent être passés sur les réponses BFCI dès qu'elles seront disponibles.

1. **Somme des délégations** : la grille couvre-t-elle 100 % des dossiers produits par le volume annoncé ? Un trou dans la grille = un dossier sans décideur.
2. **Cohérence taux** : pour chaque produit, TEG recalculé à partir du taux nominal, des frais et de l'assurance annoncés. S'il dépasse le plafond annoncé, la réponse est fausse — ou le produit est usuraire.
3. **Cohérence endettement** : un cas type (revenu 500 000 FCFA, charges 200 000, échéance 150 000) doit donner un ratio identique au seuil annoncé, quel que soit le mode de calcul décrit. Toute divergence révèle une définition implicite non écrite.
4. **Cohérence volume / défaut** : nombre de défauts annoncé ≤ nombre de dossiers annoncés ; taux de défaut recalculé et comparé au taux cité.
5. **Cohérence temporelle** : profondeur d'historique ≤ ancienneté du système d'information annoncé. Un historique de 10 ans sur un système installé il y a 3 ans est une incohérence, sauf migration documentée.
6. **Cohérence rôles** : le nombre d'utilisateurs par rôle est-il compatible avec l'organisation décrite (nombre d'agences, d'analystes, de membres de comité) ?
7. **Cohérence conformité** : si la banque déclare un traitement automatisé de scoring et un recours à un prestataire externe, un transfert de données existe nécessairement. Une réponse qui nie le transfert contredit sa propre description technique.
8. **Cohérence des exclusions** : les critères d'exclusion cités sont-ils compatibles avec les données réellement disponibles ? Un critère qui exige une donnée non collectée est inapplicable.

---

## 5. Tableau de critique (à compléter)

Une fois les réponses disponibles, chaque ligne doit être remplie. Le tableau est volontairement **vide** : le remplir sans les réponses serait fabriquer une critique.

| Réf. | Réponse BFCI [Fictif] | Contrôle appliqué | Verdict | Relance à poser |
|---|---|---|---|---|
| B3 — délégations | — | §4.1, §4.6 | à établir | — |
| C2 — seuils | — | §4.2, §4.3 | à établir | — |
| C3/C4 — endettement, reste à vivre | — | §2.1, §4.3 | à établir | — |
| C6 — frais et assurances | — | §2.2, §4.2 | à établir | — |
| E1 — définition du défaut | — | §2.4 | à établir | — |
| E3/E4 — volumes, refus | — | §4.4, §2.4 | à établir | — |
| D5/D6 — ratios entreprises | — | §2.1 | à établir | — |
| F1–F3 — validation des modèles | — | §2.3 | à établir | — |
| H2 — LBC-FT | — | §2.5 | à établir | — |
| J2/J4 — ARTCI, transferts | — | §2.5, §4.7 | à établir | — |
| K — sécurité | — | §3 (MFA, annuaire) | à établir | — |

---

## 6. Ce que la critique devra conclure

Trois conclusions seulement sont possibles pour chaque réponse, et elles doivent être écrites telles quelles :

- **Exploitable** : chiffrée, datée, attribuée, cohérente. Elle peut devenir une exigence de paramétrage.
- **À relancer** : plausible mais incomplète ou ambiguë. Question de relance nommée, délai fixé.
- **Non exploitable** : contradictoire, invraisemblable ou vide. Elle est consignée comme **lacune bloquante** et remonte au comité de pilotage — elle ne se comble pas par une hypothèse du fournisseur.

**Ce qu'il ne faut jamais faire** : remplacer une réponse manquante par une valeur « standard du marché ». C'est ainsi qu'un outil de démonstration devient, en production, un outil qui refuse des clients solvables ou accepte des dossiers perdants — sans que personne ne sache pourquoi.

---

## 7. Action immédiate

Pour que cette mission soit réellement exécutée, il faut **les réponses BFCI** (ou, mieux, les réponses d'une banque réelle, même partielles). Deux options :

1. Déposer le document BFCI dans `documentation/audit_2026/sources/` et relancer cette mission : la grille §5 sera remplie ligne par ligne, avec les huit contrôles de cohérence exécutés et, pour les points chiffrés, un recalcul arithmétique documenté.
2. Si le document n'existe plus, considérer la v1 comme un brouillon de scénario de test et passer directement à la construction d'un **jeu de dossiers fictifs de recette** (section L.13 du questionnaire v2) : c'est plus utile qu'une critique de réponses inventées.

Dans les deux cas, le questionnaire v2 (mission 2) rend cette mission plus facile : il impose la date, la source et l'unité de chaque réponse, ce qui supprime la majorité des ambiguïtés à critiquer.
