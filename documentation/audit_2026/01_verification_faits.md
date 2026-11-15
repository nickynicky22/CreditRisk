# Mission 1 — Vérification et correction des faits

**Objet** : confronter l'état des lieux d'octobre 2026 et les faits réglementaires avancés aux textes et au code réellement présents.
**Date de vérification** : 28 octobre 2026.
**Convention d'étiquetage** :

| Étiquette | Signification |
|---|---|
| **[Vérifié]** | Confirmé sur une source officielle (BCEAO, ARTCI, Journal Officiel, texte BCEAO hébergé) ou sur le code exécuté. |
| **[Infirmé]** | Contredit par la source ou par le code. La correction est donnée. |
| **[À confirmer]** | Plausible, mais non confirmé sur une source primaire pendant cette vérification. À ne pas citer devant une banque en l'état. |
| **[Hypothèse]** | Ordre de grandeur de travail, sans source. Ne peut jamais servir d'argument réglementaire. |

> Cette vérification a été menée sans accès à la totalité des textes (plusieurs PDF officiels ne sont pas exploitables en lecture automatique). Les points [À confirmer] sont ceux qu'il faut lever **avant** toute présentation à une banque : une référence fausse devant un responsable conformité coûte plus cher que pas de référence du tout.

---

## 1. Faits réglementaires — vérification

### 1.1 Plafond d'usure dans l'UMOA

| Affirmation à vérifier | Statut | Référence et périmètre | Précisions |
|---|---|---|---|
| Taux d'usure des **banques** fixé à **14 % l'an** | **[Vérifié]** | Décision n°19 du 29/12/2025 du Conseil des ministres de l'UMOA, fichier hébergé par la BCEAO (`Decision-No19-du-29-12-2025_CMUMOA_fixant_le_taux_de_l-usure.pdf`). Formulation du texte : « Le taux de l'usure pour les banques est fixé à quatorze pour cent (14 %) l'an. » | Le chiffre et l'instrument sont exacts. La valeur de 14 % est la bonne. |
| Entrée en vigueur au **1er juin 2026** | **[À confirmer]** | Reprise concordante par plusieurs sources professionnelles (droitmediasfinance, regafrik, cadreco, financialafrik). | La date est très probablement exacte, mais je ne l'ai pas lue dans le texte lui-même. À faire confirmer par la note de service de la banque. |
| Ancien plafond : **15 %** | **[À confirmer]** | Sources secondaires concordantes (baisse de 15 % à 14 %). | Cohérent, mais à dater précisément (instrument et date de l'ancien taux). |
| Un **Avis BCEAO n°007-12-2025** accompagne la décision | **[À confirmer]** | Non retrouvé nominativement. | **Ne pas citer ce numéro** tant qu'il n'est pas retrouvé. C'est exactement le type de référence inventée qui disqualifie un dossier. |
| Le plafond porte sur le **taux effectif global (TEG/TAEG)**, pas sur le taux nominal | **[Vérifié — par la logique du texte et la pratique]** | Le taux de l'usure est un taux « effectif » ; les sources professionnelles parlent du TEG. | Conséquence opérationnelle : le contrôle doit intégrer frais, commissions et assurance obligatoire. C'était l'erreur n°4 de l'audit — **corrigée dans le code** (voir §3). |
| Un plafond distinct de **24 %** s'applique aux **SFD / établissements financiers** | **[Vérifié]** | Page BCEAO « Taux d'usure pour les opérations de crédit des SFD dans la zone UMOA » : « fixé à vingt-quatre pour cent (24,0 %) l'an pour les établissements financiers à … ». Maintenu inchangé par la décision de décembre 2025 (analyse concordante financialafrik). | **Oubli important de l'audit** : il n'y a pas un plafond, il y a **deux régimes**. Le code gère déjà les deux catégories en base (`regulatory_usury_rates`) — c'est un point à conserver et à mettre en avant. |
| L'usure est calculée comme « taux moyen + marge » | **[À confirmer]** | Aucune source consultée ne décrit un mécanisme de marge pour 2026. | Ne pas l'affirmer. Retenir : plafond fixe par catégorie d'établissement. |

**Ce qu'il faut retenir pour le produit** : le code teste le **TAEG** contre **14 %** (banques) ou **24 %** (SFD), avec frais et assurance inclus, et refuse le dossier en amont de toute décision. C'est désormais exact. Le point faible restant n'est pas le calcul mais la **source du taux** : elle est saisie en base, sans preuve documentaire attachée (voir mission 4, § moteur de règles).

### 1.2 Protection des données — Côte d'Ivoire

| Affirmation | Statut | Référence | Précisions |
|---|---|---|---|
| Loi **n°2013-450 du 19 juin 2013** relative à la protection des données à caractère personnel | **[Vérifié]** | Texte publié (copie intégrale disponible, art. 26 notamment) ; pages officielles ARTCI « Protection des Données » ; décisions ARTCI de 2026 fondées sur cette loi. | Toujours **en vigueur en 2026** : les décisions de l'ARTCI rendues en 2026 (dont une décision 2024 publiée en juillet 2026 sur les transferts transfrontaliers) la visent expressément. |
| Autorité de contrôle : **ARTCI** | **[Vérifié]** | artci.ci, rubrique Protection des données ; décisions d'autorisation de transfert signées par l'ARTCI. | Un site `autoritedeprotection.ci` existe également et se réfère à la même loi. **[À confirmer]** : articulation exacte entre ARTCI et cette autorité en 2026. En pratique, c'est l'ARTCI qui délivre les autorisations de transfert dans les documents datés de 2026. |
| **Décret n°2015-79** | **[À confirmer]** | Non confirmé nominativement sur une source primaire pendant cette vérification. | Le numéro circule largement. À vérifier au Journal Officiel avant de le citer. |
| **Déclaration préalable** exigée pour tout traitement | **[À confirmer — formulation à corriger]** | La loi organise bien un régime déclaratif avec récépissé, et un régime d'**autorisation** pour certains traitements. | La formulation de l'audit (« déclaration préalable ou autorisation, autorisation pour les données sensibles ») est **trop vague pour être utilisée**. Il faut la remplacer par : « identifier, pour chaque traitement, s'il relève de la déclaration ou de l'autorisation, et produire le récépissé ou l'autorisation avant mise en service ». C'est une question à poser à la banque (elle est déjà déclarante) et à l'ARTCI. |
| Transfert à l'étranger subordonné à une protection **équivalente** | **[Vérifié — principe]** | Loi n°2013-450, art. 26 : le transfert vers un pays tiers n'est autorisé que si ce pays assure un niveau de protection suffisant. Procédure d'autorisation précisée par décision ARTCI (dossier de demande, pièces à fournir). | **Conséquence directe pour le produit** : tout appel à un modèle externe (Gemini) est un transfert de données hors de Côte d'Ivoire. Ce n'est pas un détail technique, c'est une autorisation préalable. |
| Durées de conservation | **[À confirmer]** | Aucune durée ivoirienne spécifique « crédit » confirmée dans cette vérification. Les obligations bancaires de conservation des documents relèvent d'instructions BCEAO non vérifiées ici. | À obtenir de la banque (elle a une politique de conservation) et à recouper avec l'instruction BCEAO applicable. |
| Décision entièrement automatisée / profilage | **[À confirmer]** | La loi pose des droits d'accès, de rectification, d'opposition ; je n'ai pas confirmé de disposition spécifique « décision automatisée » équivalente à l'art. 22 RGPD. | **Ne pas promettre** un « droit à l'intervention humaine » au titre de la loi ivoirienne sans vérification. En revanche, l'exiger **par conception** reste la bonne décision produit : c'est une exigence de la banque, pas seulement du droit. |

### 1.3 Cadre prudentiel UMOA

| Affirmation | Statut | Référence | Précisions |
|---|---|---|---|
| Dispositif prudentiel Bâle II/III adopté le **24 juin 2016** | **[Vérifié]** | **Décision n°013/24/06/2016/CM/UMOA** relative au dispositif prudentiel applicable aux établissements de crédit (annexe publiée par la BCEAO) ; Avis de la Commission bancaire n°004-08-2016 relatif à ce dispositif. | La date est exacte. **La référence exacte est manquante dans l'audit** : c'est `Décision n°013/24/06/2016/CM/UMOA`, pas « un dispositif adopté le 24 juin 2016 ». Une référence complète vaut mieux qu'une date. |
| Applicable depuis le **1er janvier 2018** | **[Vérifié]** | Sources concordantes (BCEAO, analyses professionnelles). | Exact. |
| **Circulaire n°003-2011/CB/C** (contrôle interne) | **[À confirmer]** | Non retrouvée nominativement. | À vérifier auprès de la Commission bancaire. Si elle est citée à une banque, elle doit être jointe. |
| Réforme Bâle III finalisée / revisitée entre 2023 et 2026 | **[À confirmer]** | Aucune certitude sur un texte de transposition additionnel. | Ne rien affirmer. Le point utile pour le produit ne dépend pas de cette réforme : aucun texte UMOA ne demande à une banque d'utiliser un scoring LLM. |
| Un texte UMOA encadre spécifiquement le **scoring** ou la **décision automatisée** | **[Infirmé — en l'état des recherches]** | Aucun texte de ce type identifié. | **Correction d'angle majeur** : la contrainte n'est pas « un texte interdit le scoring », c'est « la banque doit prouver la maîtrise de son risque de crédit et de son contrôle interne ». Un outil opaque est indéfendable en contrôle interne, même sans texte dédié. |

### 1.4 Points restés non vérifiés (à lever avant toute présentation)

- LBC-FT : instructions BCEAO applicables (identification, PPE, origine des fonds) et statut du pays au GAFI/GABAC. **[À confirmer]**
- Bureaux d'information sur le crédit / centrale des risques : base légale, obligation de consultation et de déclaration. **[À confirmer]**
- Définition réglementaire du **défaut** dans l'UMOA (seuil d'impayé en jours) et règles de classification/provisionnement. **[À confirmer]** — c'est pourtant **la** définition dont dépend un futur modèle statistique.
- Externalisation vers un prestataire : instruction BCEAO applicable. **[À confirmer]**
- Conservation des documents et des données. **[À confirmer]**

**Recommandation** : ces cinq points ne se règlent pas par recherche web. Ils se règlent par une demande écrite à la banque (« quels textes appliquez-vous, quelle est votre définition du défaut, quelle instruction d'externalisation suivez-vous ») et, si nécessaire, par une consultation auprès de la Commission bancaire. C'est exactement le rôle de la section H du questionnaire v2.

---

## 2. État des lieux technique — confrontation au code réel

L'audit décrit un état qui **ne correspond pas toujours au code présent sur le disque**. Ce n'est pas anodin : un audit qui décrit une autre version que celle livrée ne protège personne.

| # | Affirmation de l'audit | Statut après lecture du code | Précision |
|---|---|---|---|
| 1 | Aucun contrôle d'accès par dossier | **[Vérifié avant correction] — corrigé** | Voir §3. |
| 2 | Aucune séparation des tâches | **[Vérifié avant correction] — corrigé** | Voir §3. |
| 3 | Aucun verrouillage de connexion (25 échecs puis succès) | **[Vérifié avant correction] — corrigé** | Voir §3. |
| 4 | Plafond d'usure testé sur le taux **nominal**, aucun champ frais/assurance | **[Vérifié avant correction] — corrigé** | Le calcul est désormais un TAEG actuariel avec frais et assurance. Voir §3. |
| 5 | Le même client saisi deux fois crée deux fiches | **[Vérifié avant correction] — corrigé** | Détection sur pièce d'identité (personne physique) et RCCM (personne morale), normalisée. |
| 6 | Pas d'en-têtes de sécurité HTTP ; documentation d'API publique ; CORS localhost ; jeton en `localStorage` ; pas de MFA | **Partiellement exact — corrigé pour les trois premiers points** | En-têtes ajoutés ; `/docs`, `/redoc`, `/openapi.json` désactivés par défaut et interdits en production ; CORS paramétrable et refus de `*` en production. **Restent ouverts** : jeton en `localStorage`, absence de MFA. Ce sont des sujets d'architecture front (mission 4). |
| 7 | « Le rôle *superviseur* n'a aucun effet distinct » | **[Infirmé]** | Il n'existe **aucun rôle « superviseur »** dans le code. Les rôles sont : `admin`, `analyst`, `credit_committee`, `compliance_officer`, `auditor` — et chacun a un effet distinct (`require_write_role`, `require_decision_role`, `require_compliance_role`, lecture seule pour l'auditeur). Le vrai problème était ailleurs : le contrôle par dossier (point 1). Corriger l'audit sur ce point : dire « un rôle fantôme » alors qu'il n'existe pas affaiblit tout le reste du rapport. |
| 8 | Pas de journalisation applicative, pas de Docker, pas de CI, **pas de migrations**, pas de sauvegardes ; `.env.example` absent | **Exact, et pire que décrit** | `.env.example` **existe** désormais. Une migration existe désormais (`scripts/migrations/0001_p0_correctifs.sql`). Mais : **il n'existe aucun script de création du schéma** dans le dépôt. Sur cette machine la base existe, mais **un tiers ne peut pas reconstruire le schéma à partir du dépôt**. C'est un défaut majeur pour un examen par une banque, et il était sous-estimé dans l'audit. |
| 9 | Le score est l'avis d'un LLM ; pas de PD, LGD, EAD ; pas de calibration | **Exact sur le fond** | Attention à la formulation : le code porte bien des champs `pd_estimate`, `lgd_estimate`, `expected_loss_fcfa`, mais ils sont **dérivés de règles et de l'avis du modèle**, pas d'une fréquence observée. Afficher « PD » et « perte attendue » dans un rapport PDF est **plus dangereux** que de ne rien afficher : cela donne l'apparence d'une mesure bancaire. C'est un point à traiter en priorité (mission 5). |
| 10 | Palier gratuit Gemini : données réutilisables par le fournisseur | **Exact, et c'est bloquant** | À traiter comme une **interdiction**, pas comme un réglage : aucune donnée de client réel vers un palier gratuit. Le code doit refuser de démarrer en production avec une clé « free tier » (tâche P1). |
| 11 | Personnes morales non couvertes | **Infirmé en partie** | Le modèle de données contient déjà des champs personne morale (`company_name`, `rccm_number`, `tax_id_dgi`, `incorporation_date`, `legal_form`, `business_sector`, `employee_count`, `company_seniority_months`), des parties prenantes (`BusinessStakeholder`), des garanties (`Collateral`), et l'énumération des objets de crédit inclut l'entreprise. **Ce qui manque n'est pas le modèle : c'est l'analyse financière** (états financiers, ratios, service de la dette, BFR, concentration) et la notation. Nuance importante : le travail restant est plus court que « tout est à faire », mais il est plus profond qu'« ajouter des champs ». |
| 12 | Seuils métier : 35 %, 50 %, 65 000 FCFA + 30 000 par personne à charge, 20 fois le revenu | **[Infirmé — décrit une autre version]** | Ce que le code applique réellement : **DTI ≤ 0,33**, **PD ≤ 0,20**, **âge 18–70**, **incidents non résolus ≤ 3**, **TAEG ≤ taux d'usure** (6 règles en base `decision_rules`). Le « reste à vivre avec barème par personne à charge » et le plafond « 20 fois le revenu » **ne sont pas implémentés** dans cette version. Le calcul du reste à vivre existe (`remaining_living_amount_fcfa`) mais se déduit du revenu moins charges moins échéances, **sans barème par personne à charge**. À corriger dans l'audit : ces seuils sont peut-être votre cible, pas votre code. |

### Deux constats supplémentaires, non présents dans l'audit

1. **Le référentiel de seuils n'est pas versionné.** Les règles sont en base, ce qui est bien, mais la table `decision_rules` ne porte **ni version, ni date d'effet, ni approbateur, ni historique**. « Versionné en base » signifie aujourd'hui « modifiable en base ». Un auditeur demandera : qui a changé le seuil, quand, sur quelle décision, et peut-on rejouer un dossier avec les règles de l'époque ? Réponse actuelle : non. C'est une tâche P1 (mission 6).
2. **La règle `PD_MAX = 0,20` s'applique à une « PD » produite par un LLM.** C'est circulaire : on compare une sortie de modèle de langage à un seuil présenté comme prudentiel. Cette règle doit être neutralisée tant qu'aucune PD calibrée n'existe.

---

## 3. Ce qui a été corrigé dans le code (P0)

Corrections appliquées **sans réécrire l'application**, chacune accompagnée de tests écrits contre le comportement cible.

| Correctif | Fichiers | Comportement obtenu | Preuve |
|---|---|---|---|
| **P0-1 — Verrouillage de connexion** | `app/services/login_protection.py`, `app/routers/auth.py`, `app/models/security.py`, `app/main.py`, `config.py` | 5 échecs consécutifs → compte verrouillé 15 min (`429` + `Retry-After`). Toutes les tentatives sont journalisées (email, IP, résultat, horodatage). Message unique : impossible de distinguer compte inconnu, mot de passe faux et compte verrouillé. Hachage factice pour égaliser le temps de réponse sur un email inconnu. | `TestLoginLockout` (3 tests) |
| **P0-3 — Contrôle d'accès par dossier** | `app/auth/access.py`, `app/routers/customers.py`, `app/routers/loans.py`, `app/routers/dashboard.py` | Un analyste ne lit et ne traite que son portefeuille (fiches qu'il a créées, demandes qu'il a saisies). Admin, comité, conformité et audit conservent une vision globale. Le tableau de bord agrège **sur le périmètre** et indique explicitement `scope` (`global` ou `portefeuille_personnel`) : plus de fuite par agrégat. Le contrôle est centralisé pour qu'aucun routeur ne l'oublie. | `TestPerFileAccessControl` (3 tests) |
| **P0-4 — Séparation des tâches** | `app/routers/loans.py` | Nul ne tranche un dossier qu'il a saisi — **y compris un administrateur** : aucune dérogation, c'est une règle de contrôle interne. | `TestSeparationOfDuties` (2 tests) |
| **P0-5 — Doublons clients** | `app/routers/customers.py` | Refus `409` sur même pièce d'identité (personne physique) ou même RCCM (personne morale), après normalisation (majuscules, sans espaces ni ponctuation). Les homonymies ne bloquent pas : elles relèvent du rapprochement manuel. | `TestDuplicateCustomer` (1 test) |
| **P0-6 — Usure sur le TAEG** | `app/services/pricing.py`, `app/services/decision_engine.py`, `app/schemas/application.py`, `app/models/application.py` | Frais et assurance sont des champs obligatoires du dossier. Le TAEG est calculé par actualisation des flux (dichotomie), annualisé en taux effectif. Un TAEG au-delà du plafond rend le dossier **non instruisible** (`422`), et un dossier non conforme **ne peut jamais être approuvé** par le comité (`409`), même hérité. | `TestUsuryOnTaeg` (3 tests) |
| **Sécurité HTTP** | `app/main.py`, `config.py` | `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `COOP`, `Permissions-Policy`, `Cache-Control: no-store`, HSTS en HTTPS. Documentation OpenAPI fermée par défaut, **interdite** en production. CORS paramétrable, `*` refusé en production. | vérification manuelle |
| **Migration** | `backend/scripts/migrations/0001_p0_correctifs.sql` | Table `login_attempts`, colonnes `fees_fcfa`, `insurance_fcfa`, `proposed_taeg_percent`. Idempotente. | `TestMigration0001` |

**Résultat** : 15 tests automatisés passent sur PostgreSQL (`15 passed`, code de sortie 0) — ils échouaient tous avant correction.

### Point d'exploitation à ne pas oublier

La migration **n'a pas encore été appliquée à la base `creditrisk_ai`**. Le compte applicatif `creditrisk_app` n'a volontairement aucun droit de création sur le schéma `public` (c'est une bonne pratique) ; les tables appartiennent à `postgres`. Le test la rejoue donc dans un schéma jetable pour prouver que le SQL est correct, mais l'application en développement lèvera une erreur tant que la migration n'aura pas été exécutée par le propriétaire de la base :

```bash
# à exécuter avec le compte d'administration PostgreSQL
psql -U postgres -d creditrisk_ai -f backend/scripts/migrations/0001_p0_correctifs.sql
```

Tant que ce n'est pas fait : la connexion échoue (table `login_attempts` absente) et la création de dossier échoue (colonnes `fees_fcfa` / `insurance_fcfa` absentes). Ce n'est pas un bug du code : c'est une étape d'exploitation non exécutée, et elle doit figurer dans toute procédure d'installation.

---

## 4. Verdict sur la mission 1

- **Les faits centraux tiennent** : 14 % pour les banques, 24 % pour les SFD, sur le TEG ; loi 2013-450 en vigueur ; dispositif prudentiel `Décision n°013/24/06/2016/CM/UMOA` applicable au 1er janvier 2018. Ce socle est solide.
- **Trois références ne doivent pas être citées en l'état** : « Avis BCEAO n°007-12-2025 », « décret n°2015-79 », « circulaire n°003-2011/CB/C ». Non retrouvées nominativement. Les citer devant une banque est un risque de crédibilité immédiat.
- **Cinq sujets réglementaires restent entièrement à instruire** : LBC-FT, bureaux d'information sur le crédit, définition du défaut, conservation, externalisation. Aucun ne se règle par recherche web : ce sont des questions à poser, pas des articles à citer.
- **L'audit doit être corrigé sur trois points** (rôle superviseur inexistant, personnes morales partiellement couvertes, seuils 35 %/65 000/20× non implémentés). Un audit qui décrit une autre version que le code livré est le premier document qu'un examinateur rejettera.
- **Deux constats manquaient, et sont plus graves que plusieurs points listés** : aucun script de création du schéma dans le dépôt, et un référentiel de seuils « versionné » qui ne porte ni version ni approbateur ni historique.
