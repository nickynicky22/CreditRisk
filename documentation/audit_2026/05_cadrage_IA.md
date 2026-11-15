# Mission 5 — Cadrage de la question de l'IA

**Question posée** : quelle place donner à l'intelligence artificielle dans un outil d'aide à la décision de crédit destiné à une banque de l'UMOA ?

**Réponse courte** : l'IA n'est pas le problème, et ce n'est pas la solution. La valeur d'un tel outil vient des **règles explicites, des calculs justes et de la traçabilité**. Un modèle de langage peut, au mieux, **rédiger** ce que les règles ont décidé. Il ne peut pas le **décider** — et il ne doit jamais en avoir l'apparence.

**Le piège à éviter absolument** : produire un « score bancaire » en pondérant des règles choisies arbitrairement (0,3 × endettement + 0,2 × stabilité + …). Ce n'est pas un modèle. C'est une opinion avec une décimale. Aucun nombre de tests unitaires ne la transformera en mesure.

---

## 1. Ce que l'existant fait réellement

| Élément | Réalité dans le code |
|---|---|
| Calculs d'endettement, de reste à vivre, de stabilité | **Déterministes**, sans IA. C'est le socle, et c'est la bonne partie. |
| Avis (score, niveau de risque, décision suggérée, explication) | Produit par **Gemini** via `google-genai`, avec repli sur des règles locales si l'appel échoue. |
| Champs `pd_estimate`, `lgd_estimate`, `expected_loss_fcfa` | **Présents et affichés**, mais non calibrés : ce sont des sorties de règles ou de modèle de langage. |
| Seuils dans le prompt | Écrits **en dur** dans le prompt, en plus de la base. Deux sources de vérité = divergence garantie. |
| Palier gratuit | Le fournisseur peut réutiliser les données. **Incompatible** avec des données de clients. |

**Le problème n'est pas « l'IA se trompe »**. Le problème est qu'aujourd'hui l'outil **présente une opinion comme une mesure** : un rapport PDF qui affiche « PD 12,4 % » et « perte attendue 248 000 FCFA » laisse croire à une fréquence observée. C'est ce point précis qui disqualifierait l'outil devant un responsable du risque, bien plus que l'usage d'un LLM.

---

## 2. Les quatre options

### Option A — Règles métier seules (aucune IA)

**Principe** : la banque écrit ses règles ; l'outil les applique, calcule les indicateurs, et l'analyste décide. Aucun modèle.

| Critère | Évaluation |
|---|---|
| **Conditions** | Politique de crédit écrite et disponible ; seuils approuvés ; rôles et délégations définis. |
| **Risques** | Rigidité (une règle ne capte pas les interactions) ; seuils mal calibrés appliqués uniformément ; effet de bord : les règles bloquent parfois de bons clients. |
| **Données nécessaires** | Aucun historique requis. C'est l'option accessible **aujourd'hui**. |
| **Validation requise** | Validation **métier** des règles (comité de crédit), pas validation statistique. |
| **Réglementaire** | Aucune question de transfert de données. Aucune question de fournisseur. |
| **Délai** | Immédiat (c'est l'état actuel du socle). |
| **Verdict** | **Base obligatoire de toute architecture.** C'est l'option à consolider d'abord. |

**Ce qu'il faut faire pour la rendre défendable** : versionner les règles, les faire approuver, figer un snapshot par dossier, supprimer les seuils écrits en dur dans le prompt.

### Option B — Modèle statistique validé (scoring)

**Principe** : un modèle de probabilité de défaut, entraîné sur l'historique de la banque, calibré, validé indépendamment.

| Critère | Évaluation |
|---|---|
| **Conditions** | Historique exploitable : **au moins 2 000–3 000 dossiers octroyés**, dont **au moins 100–200 défauts** (ordres de grandeur usuels, **[Hypothèse]** — aucune source UMOA publique ne fixe de minimum) ; définition unique du défaut ; données de refus conservées ; traçabilité des variables à la date de décision. |
| **Risques** | Biais de sélection (refus absents) ; surapprentissage sur un petit échantillon ; instabilité (dérive de population) ; discrimination indirecte (âge, sexe, région) ; faux sentiment de scientificité. |
| **Données nécessaires** | Dossiers + résultats observés + caractéristiques **au moment de la décision** (pas mises à jour après) ; profondeur de 3 à 5 ans ; contrôle qualité documenté. |
| **Validation requise** | Validation **indépendante** : discrimination (AUC/Gini), stabilité, calibration (écart prévu/réalisé par classe), analyse des variables, test de robustesse, documentation de développement, revue périodique. |
| **Réglementaire** | Explicabilité et non-discrimination à démontrer ; le modèle doit pouvoir être rejoué. |
| **Délai** | 6 à 12 mois après disponibilité des données (collecte, nettoyage, développement, validation). |
| **Verdict** | **Seule option qui produit une vraie PD.** À ne pas démarrer avant que la banque ait fourni l'historique et accepté la définition du défaut. |

**Point dur** : aujourd'hui la banque n'a rien fourni. Un modèle statistique est donc **impossible** — pas difficile, impossible. Le dire clairement est plus utile que de livrer une régression logistique sur 40 lignes synthétiques.

### Option C — Modèle de langage hébergé localement

**Principe** : un modèle ouvert (Llama, Mistral, Qwen…) exécuté sur un serveur de la banque ou du centre de données ivoirien. Aucune donnée ne sort.

| Critère | Évaluation |
|---|---|
| **Conditions** | Serveur GPU (ou CPU performant) ; compétence d'exploitation (mise à jour, supervision, sécurité) ; budget matériel ; version du modèle figée et documentée. |
| **Risques** | Coût d'exploitation ; qualité inférieure aux modèles frontière ; **hallucinations** sur des chiffres ; dérive si le modèle est mis à jour sans validation ; surface d'attaque (le modèle est un composant logiciel de plus). |
| **Données nécessaires** | Aucune donnée de sortie : le modèle reste interne. |
| **Validation requise** | Jeu de tests de non-régression sur les textes générés (pas sur les décisions) ; revue des sorties ; version figée. |
| **Réglementaire** | Aucun transfert de données : c'est son avantage principal. Coût : la charge d'exploitation. |
| **Verdict** | **Pertinent pour la rédaction** (synthèse de dossier, commentaire de ratios), pas pour la décision. |

### Option D — Modèle externe avec pseudonymisation

**Principe** : appel à un fournisseur (Gemini, GPT, autre), avec suppression ou remplacement des identifiants directs avant l'envoi.

| Critère | Évaluation |
|---|---|
| **Conditions** | Contrat avec **garantie de non-réutilisation** des données pour l'entraînement ; **palier payant** (le gratuit autorise la réutilisation) ; pseudonymisation technique (identifiants directs retirés, identifiants indirects évalués) ; **autorisation de transfert** au titre de l'art. 26 de la loi n°2013-450 **[Vérifié — principe]** ; journalisation des envois. |
| **Risques** | **Réidentification** par recoupement (date de naissance + commune + profession + montant = souvent unique) ; changement de politique du fournisseur ; indisponibilité ; dépendance ; transfert non autorisé = manquement. |
| **Données nécessaires** | Uniquement des données **agrégées et non identifiantes** (ratios, tranches, indicateurs) — jamais de nom, jamais de pièce d'identité, jamais de date de naissance exacte. |
| **Validation requise** | Analyse d'impact sur la vie privée ; validation du schéma de pseudonymisation ; test de non-réidentification ; revue annuelle du contrat. |
| **Réglementaire** | C'est l'option **la plus lourde** : transfert, sous-traitance, réidentification. À ne considérer qu'après les options A et C. |
| **Verdict** | **Déconseillée** pour un outil de crédit. Le gain (un texte mieux rédigé) ne justifie pas le risque (transfert de données de solvabilité). |

---

## 3. Comparaison synthétique

| | A. Règles | B. Statistique | C. LLM local | D. LLM externe |
|---|---|---|---|---|
| Produit une PD | non | **oui** | non | non |
| Données historiques requises | non | **oui (massives)** | non | non |
| Transfert de données | non | non | non | **oui** |
| Validation indépendante | métier | **statistique** | tests de sortie | tests + AIPD |
| Coût d'exploitation | faible | moyen | **élevé (GPU)** | moyen (abonnement) |
| Explicabilité | **totale** | moyenne | faible | faible |
| Accessible aujourd'hui | **oui** | non | oui (avec matériel) | oui (avec autorisation) |
| Risque principal | rigidité | biais, instabilité | coût, hallucination | **conformité** |

---

## 4. Recommandation

### 4.1 Trajectoire en trois temps

**Temps 1 — maintenant : Option A, proprement.** Supprimer l'avis de LLM du chemin de décision. L'outil calcule, applique des règles versionnées, affiche un résultat, laisse l'analyste décider. Aucune IA dans la décision. Cela ne demande **aucune donnée nouvelle** et rend l'outil immédiatement présentable.

**Temps 2 — pendant le pilote : préparation de B.** Instrumenter la collecte : décision, motif, résultat observé à 6/12/18/24 mois, statut de remboursement. C'est la seule façon d'avoir un jour un modèle. Le pilote doit être conçu comme une **machine à produire des données de résultat**, pas seulement comme une démonstration.

**Temps 3 — si et seulement si les données existent : B, validé indépendamment.** Tant que la banque n'a pas fourni un historique exploitable et accepté une définition unique du défaut, B reste un projet, pas une tâche.

### 4.2 Rôle résiduel du modèle de langage

Un LLM peut être utile, **hors décision**, pour :
- rédiger une **synthèse** du dossier à partir de données déjà calculées (avec vérification humaine) ;
- expliquer en langage clair un refus, à partir du **résultat des règles** (le texte explique, il ne juge pas) ;
- aider à **qualifier** un motif de refus saisi en texte libre (catégorisation), avec contrôle.

Dans ces trois usages, le LLM ne produit **aucun chiffre**. C'est la règle qui rend son usage défendable : *le modèle de langage n'a pas le droit d'inventer un nombre*.

### 4.3 Ce qu'il faut retirer de l'interface et des rapports

| À retirer | Pourquoi | Remplacer par |
|---|---|---|
| « Score IA 78/100 » | note sans échelle ni calibration | résultat des règles (nombre de règles passées/échouées) |
| « PD 12,4 % » | fréquence non observée | « non disponible : aucun modèle calibré » |
| « Perte attendue 248 000 FCFA » | calcul EAD × PD × LGD sur des entrées fictives | rien, ou un calcul explicite **si** PD et LGD sont sourcées |
| « Décision suggérée : refus » | déplace la responsabilité | « règle bloquante : DTI 0,41 > 0,33 (version R-2026-03, approuvée le …) » |

Ce retrait n'est pas une régression : c'est ce qui distingue un outil de démonstration d'un outil qu'un risque accepte de regarder.

---

## 5. Conditions à remplir avant tout usage d'IA en production

1. **Palier payant obligatoire** si un fournisseur externe est utilisé. Le code doit **refuser de démarrer** en production si la configuration correspond au palier gratuit. Aucune donnée de client réel vers un service qui se réserve le droit de réutiliser les données.
2. **Aucune donnée identifiante** dans un prompt : ni nom, ni pièce d'identité, ni adresse, ni date de naissance exacte, ni numéro de compte. Test automatisé sur le payload envoyé.
3. **Seuils dans une seule source** : la base versionnée. Le prompt reçoit les seuils en paramètre ; il n'en contient aucun en dur.
4. **Traçabilité de chaque appel** : modèle, version, empreinte du prompt, horodatage, résultat, décision prise. Un appel non tracé est un appel non défendable.
5. **Repli explicite** : si le modèle est indisponible, l'outil fonctionne **sans lui** et l'indique dans le dossier. Le repli ne doit pas changer la décision.
6. **Validation documentée** avant mise en service : jeu de tests, revue des sorties, signature du responsable risque.
7. **Autorisation de transfert** si un fournisseur étranger est utilisé (art. 26, loi n°2013-450). Sans autorisation, pas d'appel — même pseudonymisé.

---

## 6. Ce qu'il ne faut pas promettre

- « Notre IA détecte les bons clients » : non démontré, non démontrable sans historique.
- « Score calibré sur les données du marché » : il n'existe pas de données de marché accessibles pour ce projet.
- « Explicable, donc conforme » : l'explicabilité ne remplace ni la validation du modèle ni la base légale du traitement.
- « Anonymisé, donc hors périmètre » : la pseudonymisation n'est pas l'anonymisation. Une donnée pseudonymisée reste une donnée personnelle.

---

## 7. Décision à faire trancher par la banque

| Question | Options | Recommandation |
|---|---|---|
| L'avis automatisé doit-il apparaître dans le dossier ? | oui, comme élément / non, retiré | **non**, retiré tant qu'il n'est pas validé |
| Un fournisseur externe est-il acceptable ? | oui avec contrat + autorisation / non | **non** au stade du pilote |
| Qui valide un modèle ou un changement de seuil ? | comité des risques / validation indépendante | **validation indépendante**, puis comité |
| Que doit afficher un rapport de refus ? | le score / les règles violées | **les règles violées**, avec version et date |

**En une phrase** : l'outil doit être capable de dire « ce dossier est refusé parce que la règle DTI-0.33, version R-2026-03 approuvée le 12 mars 2026, n'est pas satisfaite (0,41) », et de le prouver deux ans plus tard. Aucun modèle de langage n'est nécessaire pour cela — et c'est précisément pourquoi cette phrase est crédible.
