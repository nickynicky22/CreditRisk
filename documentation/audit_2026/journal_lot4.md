# Journal du LOT 4 — IA et explicabilité

Date : 5 novembre 2026.
Périmètre : l'indice de risque et la décision suggérée restent calculés par le
moteur de règles déterministe. L'IA ne fait qu'expliquer un dossier déjà
instruit : elle ne décide pas, ne reçoit aucun identifiant et ne peut pas
contredire les règles. Trois modes sont configurables (désactivé par défaut,
local, Gemini réservé aux données synthétiques), avec repli local sur toute
défaillance.

---

## 1. Fichiers créés ou modifiés

### Backend — nouveaux fichiers

| Fichier | Rôle |
|---|---|
| `backend/app/services/rule_referential.py` | Instantané versionné du référentiel personnes physiques : règles, seuils, taux d'usure, bornes de l'indice, empreinte SHA-256 et code de version (`PP-<date>-<8 hex>`). Le prompt ne lit que cet instantané. |
| `backend/app/services/ai_assistant.py` | Interface `ExplanationProvider`, fournisseurs `LocalProvider` et `GeminiProvider`, schéma de sortie strict, détection de contradiction, repli par modèle de texte, classification des erreurs (quota, délai, réseau, HTTP, réponse invalide). |
| `backend/app/services/ai_rate_limit.py` | Limite proactive de débit par utilisateur : fenêtres glissantes minute et jour, calcul du `Retry-After`. |
| `backend/app/routers/ai.py` | `POST /ai/loans/{application_id}/summary` : renvoie séparément le résultat des règles et le texte d'explication, signale et journalise les contradictions. |
| `backend/tests/test_lot4_ia.py` | 13 tests, aucun appel réseau réel (transport remplacé ou interdit). |

### Backend — fichiers modifiés

| Fichier | Modification |
|---|---|
| `backend/app/config.py` | `AI_MODE`, `AI_DATA_CLASSIFICATION`, `AI_TIMEOUT_SECONDS`, `AI_RATE_LIMIT_PER_MINUTE`, `AI_RATE_LIMIT_PER_DAY`, paramètres du fournisseur local et de Gemini. Mode désactivé et données « réelles » par défaut. |
| `backend/app/main.py` | `validate_ai_configuration()` au démarrage (trois modes, palier payant en production, clé requise, cloud interdit sur données réelles) et montage du routeur `ai`. |
| `backend/app/services/decision_engine.py` | L'indice est nommé `risk_index` ; l'explication issue des règles annonce « indice de risque issu de règles, sans probabilité de défaut calibrée » et la version du référentiel. |
| `backend/app/services/risk_models.py` | `compute_risk_index()` remplace le « score de crédit » ; `compute_credit_score()` conservé comme alias interne, jamais utilisé dans un libellé utilisateur. |
| `backend/app/schemas/application.py` | `risk_index` exposé ; `score_final` conservé pour les clients historiques ; PD, LGD et perte attendue volontairement absentes du contrat. |
| `backend/app/routers/loans.py` | Résultats d'instruction et de liste alignés sur `risk_index` ; instantané du référentiel transmis. |
| `backend/app/routers/dashboard.py` | `average_risk_index` et `average_risk_index_by_client_type` ; le compteur `company_without_score` alimente « dossiers sans indice unique ». |
| `backend/tests/test_p1_gouvernance.py` | Garde-fou de palier complété par la classification des données (cloud refusé sur données réelles). |
| `backend/.env.example` | Bloc IA documenté : modes, classification, délais, limites de débit, fournisseur local, Gemini, palier. |

### Frontend — fichiers créés ou modifiés

| Fichier | Rôle |
|---|---|
| `frontend/src/pages/MethodPage.tsx` | Fiche de la méthode : nature de l'indice, ce que la méthode n'est pas, référentiel et seuils, explication assistée, limites connues. |
| `frontend/src/components/RiskIndex.tsx` | Affichage de l'indice de risque issu de règles, avec la mention explicite « ce n'est pas une probabilité de défaut calibrée ». |
| `frontend/src/pages/LoanDetailPage.tsx` | Deux blocs distincts : « Explication issue des règles » et « Explication assistée » ; bandeau de contradiction, mention du repli, mode, fournisseur et version du référentiel. |
| `frontend/src/pages/LoanNewPage.tsx` | Résultat d'instruction affiché avec l'indice de risque, jamais un « score ». |
| `frontend/src/pages/DashboardPage.tsx` | « Indice de risque moyen — particuliers, issu de règles, sur 850 » ; « dossiers sans indice unique » pour les entreprises. |
| `frontend/src/types/index.ts` | Types `AiLoanSummary`, `AiStructuredExplanation`, `referential` ; `risk_index` en nom métier, `score_final` en compatibilité. |
| `frontend/src/App.tsx` | Route `/methodologie`. |
| `frontend/src/components/Layout.tsx` | Entrée de navigation « Méthode ». |
| `documentation/audit_2026/journal_lot4.md` | Ce journal. |

---

## 2. Principe : les règles décident, l'IA explique

Le moteur de règles produit, pour chaque dossier :

- l'**indice de risque** (300 à 850, bornes du référentiel) et son niveau ;
- les **indicateurs** d'endettement (DTI, PTI, FOIR, mensualité, capacité) ;
- les **alertes** et le statut de chaque règle, avec son seuil et son caractère
  bloquant ;
- la **décision suggérée** ;
- la **version du référentiel** utilisée et son empreinte.

L'IA reçoit ces faits sous forme structurée et produit uniquement un texte
d'explication. La réponse de l'API sépare explicitement les deux :

| Champ | Origine | Autorité |
|---|---|---|
| `rules.suggested_decision` | moteur de règles | fait foi |
| `rules.risk_index`, `rules.risk_level` | moteur de règles | fait foi |
| `rules.blocking_rule_codes` | moteur de règles | fait foi |
| `rules.referential_version` | instantané du dossier | traçabilité |
| `summary`, `structured` | IA ou modèle de texte local | explicatif seulement |
| `alignment`, `conflict` | contrôle de cohérence | signalement |
| `fallback` | service | indique le repli |
| `usage` | fournisseur | métadonnée, valeurs numériques seulement |

Le routeur ne modifie jamais `credit_decisions`. Si le texte de l'IA contredit
les règles :

1. le résultat des règles reste celui renvoyé et affiché ;
2. `alignment` vaut `contradicts` et `conflict.detected` vaut `true`, avec un
   message lisible par l'analyste ;
3. une ligne d'audit `AI_CONTRADICTION` est écrite avec la version du
   référentiel, la décision suggérée, les codes de règles bloquantes, la
   décision effective, le fournisseur et le modèle, et l'identifiant de requête ;
4. l'événement est journalisé (`AI_CONTRADICTION`).

Déclencheurs de contradiction : position `conteste_les_regles` déclarée par le
modèle ; recommandation positive alors que la décision est un refus, un
blocage fraude/conformité ou un KYC incomplet ; recommandation négative alors
que la décision est une approbation ; recommandation quelconque sur une revue
manuelle ; recommandation positive alors qu'une règle bloquante est en échec.

---

## 3. Trois modes et garde-fous

| Mode | Réseau | Données acceptées | Condition d'activation | Usage |
|---|---|---|---|---|
| `disabled` (défaut) | aucun | toutes | rien à configurer | explication par modèle de texte local |
| `local` | fournisseur local compatible OpenAI | réelles ou synthétiques | `AI_LOCAL_BASE_URL` non vide | Ollama, vLLM, etc. sur le réseau de la banque |
| `gemini` | cloud | **synthétiques uniquement** | `GEMINI_API_KEY`, `AI_DATA_CLASSIFICATION=synthetic`, palier payant en production | démonstration, recette |

Variables lues au démarrage :

```ini
AI_MODE=disabled                      # disabled | local | gemini
AI_DATA_CLASSIFICATION=real           # real | synthetic
AI_TIMEOUT_SECONDS=8
AI_RATE_LIMIT_PER_MINUTE=6
AI_RATE_LIMIT_PER_DAY=100
AI_LOCAL_BASE_URL=http://127.0.0.1:11434/v1
AI_LOCAL_MODEL=qwen2.5:7b
AI_LOCAL_API_KEY=
GEMINI_API_KEY=
GEMINI_MODEL=gemini-flash-latest
AI_PROVIDER_TIER=free                 # free | paid
```

Le garde-fou est double :

1. **au démarrage** — `validate_ai_configuration()` refuse un mode inconnu, un
   mode local sans URL, Gemini sans clé, Gemini sur données réelles, et en
   production un palier gratuit (réutilisation des données par le fournisseur) ;
2. **à l'exécution** — `explain_loan()` revérifie la classification avant tout
   appel cloud et bascule sur le repli local avec
   `fallback.reason = "cloud_refused_real_data"`.

`AI_ENABLED` et `AI_PROVIDER` restent acceptés pour une configuration
historique : si `AI_MODE` est vide et `AI_ENABLED=true`, le mode Gemini est
retenu. Une valeur `AI_MODE` inconnue fait échouer le démarrage plutôt que
d'être ignorée silencieusement.

---

## 4. Validation stricte et repli

La sortie du fournisseur est validée par `AIExplanationPayload` :
`extra="forbid"`, valeurs autorisées, bornes de longueur.

| Champ | Contrainte |
|---|---|
| `constat` | 20 à 600 caractères |
| `points_appui` | 0 à 5 puces, 3 à 300 caractères chacune |
| `points_vigilance` | 0 à 5 puces, 3 à 300 caractères chacune |
| `prochaine_etape` | 10 à 300 caractères |
| `position` | `suit_les_regles` \| `conteste_les_regles` \| `incertain` |
| total | 2 200 caractères au plus |

Toute défaillance déclenche le repli local, pas seulement un quota :

| Cause | `fallback.reason` |
|---|---|
| mode désactivé | `disabled` |
| cloud refusé sur données réelles | `cloud_refused_real_data` |
| fournisseur non configuré | `not_configured` |
| réponse vide, non JSON ou hors schéma | `invalid_response` |
| délai dépassé | `timeout` |
| erreur réseau | `network` |
| quota réellement dépassé | `quota` |
| autre erreur HTTP | `http_error` |

La détection de quota a été corrigée : seul un **HTTP 429** ou un code d'erreur
explicitement de quota (`quota_exceeded`, `rate_limit_exceeded`,
`resource_exhausted`, `insufficient_quota`, en `code` ou `status`) est classé
`quota`. Un 401, un 403 ou une panne 5xx devient `http_error` et n'est plus
présenté à tort comme un quota. Un test couvre le cas d'un 401 dont le corps
contient le mot « quota ».

Le repli produit un texte déterministe à partir du résultat des règles :
décision suggérée, indice et niveau, règles satisfaites et règles en échec avec
leur seuil. Il ne fait aucun appel réseau et ne dépend d'aucune clé.

---

## 5. Données envoyées, journalisation et injection

**Envoyé** (faits structurés uniquement) : statut du dossier, décision
suggérée, montant, durée, taux nominal et TEG, conformité à l'usure, frais,
assurance, commissions ; indice, bornes et niveau ; DTI, PTI, FOIR, mensualité,
capacité de remboursement, condition de solvabilité ; liste des règles (code,
libellé, seuil, statut, blocage) ; version, date d'effet, seuil d'usure et
bornes du référentiel ; rappel des limites.

**Jamais envoyé** : nom, prénom, coordonnées, numéro de client, numéro de
pièce, identifiant de dossier, identifiant d'utilisateur. Le libellé d'une
règle est le seul texte libre transmis ; il provient du référentiel
d'administration, pas de la saisie client.

**Journalisation** : les prompts ne sont jamais écrits en clair. La ligne
`AI_PROMPT` porte le mode, la version du référentiel, l'empreinte SHA-256 du
prompt et son nombre de caractères. `AI_SUMMARY` ajoute le fournisseur, le
modèle, le motif de repli et l'identifiant de requête. Aucun contenu de prompt
n'est archivé.

**Injection** : les champs texte libres sont nettoyés avant sérialisation —
suppression de `<`, `>`, des accents graves et des caractères de contrôle,
réduction des espaces, troncature à 300 caractères. Le bloc de données est
délimité par `<DOSSIER>` et le prompt système impose de traiter toute
instruction qui s'y trouve comme une donnée inerte. Le test d'injection vérifie
que `</DOSSIER>` n'apparaît qu'une fois et que `<script>` est neutralisé,
tandis que le texte hostile reste présent comme donnée inoffensive.

---

## 6. Indice de risque et fiche de méthode

Le « score » est renommé **indice de risque issu de règles** :

- l'API expose `risk_index` et `rules.risk_index` ; `score_final` subsiste
  uniquement pour les clients historiques et n'est plus présenté comme un score
  de crédit ;
- l'interface affiche « Indice de risque issu de règles », sur 850, avec la
  mention « Ce n'est pas une probabilité de défaut calibrée. La décision reste
  humaine. » ;
- le tableau de bord parle d'« indice de risque moyen — particuliers, issu de
  règles » et de « dossiers sans indice unique » pour les personnes morales ;
- la PD, la LGD et la perte attendue sont absentes des contrats d'API et ne sont
  plus citées dans les libellés destinés à l'utilisateur.

L'indice est une transformation monotone d'une estimation interne construite
par additions et plafonds déterministes (endettement, stabilité, régularité des
revenus, incidents, score BIC, KYC). Cette estimation n'est ni une fréquence de
défaut observée ni un modèle calibré : elle n'est jamais affichée et ne sert
qu'à ordonner les dossiers.

La fiche de méthode (`/methodologie`) expose :

1. la nature de l'indice et le fait que la décision reste humaine ;
2. ce que la méthode n'est pas : aucune PD calibrée, aucun apprentissage
   automatique, aucune comparabilité inter-institutions, aucune donnée
   manquante inventée ;
3. le référentiel et les seuils : version, empreinte, rattachement historique
   de la décision à l'ancienne version, séparation particuliers / entreprises ;
4. l'explication assistée : pas d'identifiant, schéma strict, repli local,
   primauté des règles, cloud refusé sur données réelles ;
5. les limites connues : qualité des données, pondérations non validées sur un
   portefeuille, calibration à suivre, explication non substituable à l'examen.

---

## 7. Limite proactive de débit

`ai_rate_limit.py` applique deux fenêtres glissantes par utilisateur
authentifié :

| Fenêtre | Valeur par défaut | Variable |
|---|---:|---|
| minute | 6 requêtes | `AI_RATE_LIMIT_PER_MINUTE` |
| jour | 100 requêtes | `AI_RATE_LIMIT_PER_DAY` |

Le contrôle a lieu **avant** tout accès fournisseur. Une limite dépassée
renvoie `429` avec un en-tête `Retry-After` (secondes restantes dans la minute,
ou jusqu'au lendemain minuit UTC pour la fenêtre journalière). La limite
s'applique aussi au mode désactivé : elle protège le service, pas seulement le
fournisseur.

Le compteur est en mémoire du processus. Il protège un déploiement mono-worker
et constitue un filet de sécurité ; il ne garantit pas un plafond global en cas
de plusieurs workers ou instances.

---

## 8. Tests

```bash
cd backend
venv/Scripts/python.exe -m pytest tests/test_lot4_ia.py -q
# 13 passed

venv/Scripts/python.exe -m pytest -q
# 169 passed
```

```bash
cd frontend
npm run build
# tsc -b && vite build : succès
```

Les 13 tests du LOT 4 ne font aucun appel réseau réel : `httpx.post` est
remplacé par un faux transport ou par une fonction qui échoue si elle est
appelée.

| Scénario | Vérification |
|---|---|
| Mode désactivé | réponse 200, `mode=disabled`, `fallback.used=true`, règles renvoyées, aucun appel réseau |
| Seuils du prompt | un seuil DTI modifié en base apparaît dans le prompt, l'ancienne valeur disparaît, la version renvoyée est celle du dossier |
| Aucun identifiant | ni nom, ni email, ni identifiant client/dossier dans la requête sérialisée au fournisseur |
| Injection | `</DOSSIER>` unique, `<script>` neutralisé, instruction hostile conservée comme donnée |
| Réponse JSON invalide | `fallback.reason=invalid_response`, décision des règles inchangée |
| Délai dépassé | `fallback.reason=timeout` |
| Erreur réseau | `fallback.reason=network` |
| 401 avec le mot « quota » | classé `http_error`, pas `quota` |
| 429 | classé `quota` |
| Contradiction | `alignment=contradicts`, `conflict.detected=true`, règle bloquante citée, décision des règles conservée, ligne `AI_CONTRADICTION` en audit |
| Garde-fou données réelles | Gemini sur `AI_DATA_CLASSIFICATION=real` refusé au démarrage |
| Mode local sur données réelles | accepté |
| Limite par minute | deux requêtes acceptées, la troisième renvoie 429 avec `Retry-After` |

---

## 9. Limites et points à valider

1. **Aucun fournisseur réel n'a été appelé.** Les adaptateurs local et Gemini
   sont couverts par un faux transport ; le contrat, les en-têtes et le corps
   sont vérifiés, pas la réponse d'un service en exploitation. À rejouer en
   recette avec le fournisseur retenu.
2. **Limiteur de débit en mémoire.** Un déploiement multi-workers ou
   multi-instances permet de dépasser les plafonds par processus. Un compteur
   partagé (Redis ou équivalent) est nécessaire avant montée en charge.
3. **Détection de contradiction heuristique.** Elle combine la position
   déclarée par le modèle et des expressions françaises (accepter, approuver,
   refuser, rejeter…). Une reformulation peut échapper au contrôle ; les règles
   restent de toute façon l'autorité et la décision n'est jamais modifiée.
4. **Dossiers antérieurs au LOT 4.** Lorsque `rules_snapshot` ne contient pas
   de version, l'explication utilise le référentiel courant et le signale dans
   le code : la traçabilité parfaite n'est garantie que pour les dossiers
   instruits après ce lot.
5. **Fonction bas niveau `chat()`.** Conservée pour compatibilité, elle appelle
   directement le fournisseur et ne porte pas le garde-fou de classification.
   Elle n'est utilisée ni par l'API ni par les tests ; à supprimer ou à
   protéger avant toute réutilisation.
6. **Repli local générique.** Le texte de repli est un modèle fixe, utile mais
   peu spécifique ; il ne remplace pas une explication rédigée par un analyste.
7. **Conditions contractuelles du cloud.** Le palier payant et la garantie de
   non-réutilisation des données doivent être confirmés avec le fournisseur ;
   le code ne peut vérifier que la variable `AI_PROVIDER_TIER`.
8. **Pas d'archivage du prompt.** Seules l'empreinte et la taille sont
   journalisées. Un prompt contesté ne peut pas être reconstitué à partir des
   journaux ; c'est un choix de minimisation, pas une capacité d'audit du
   contenu.
9. **Fiche de méthode non vue dans un navigateur.** Elle est compilée et
   routée (`/methodologie`, entrée « Méthode »), mais aucun contrôle visuel
   n'a été fait dans ce lot.
10. **Indice non calibré.** Aucune performance (pouvoir discriminant, taux de
    défaut par niveau) n'a été mesurée sur un portefeuille historique. La fiche
    de méthode le dit explicitement ; ce point reste à instruire avant tout
    usage élargi.
11. **Pas de test d'interface pour le bandeau de contradiction.** Le
    signalement est vérifié au niveau API et en audit, pas par un parcours
    navigateur.

---

## 10. Migration

Aucune migration de schéma pour ce lot.

- La version du référentiel est calculée à l'exécution à partir de
  `decision_rules` et `regulatory_usury_rates`, puis enregistrée dans
  `credit_decisions.rules_snapshot`, colonne déjà présente.
- Le mode est une configuration d'environnement ; un changement de mode ou de
  seuil impose un redémarrage de l'API.
- Retour arrière : `AI_MODE=disabled` suffit à supprimer tout appel réseau. Les
  décisions et leurs instantanés déjà enregistrés restent lisibles.
- Les nouveaux réglages sont documentés dans `backend/.env.example` ; aucune
  valeur de secret n'y figure.
