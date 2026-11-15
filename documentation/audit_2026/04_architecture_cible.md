# Mission 4 — Architecture cible (personnes physiques et personnes morales)

**Principe directeur** : l'outil ne doit jamais être le lieu où vit la politique de crédit. Il doit être le lieu où la politique de crédit **s'applique, se prouve et se rejoue**. Tout ce qui n'est pas rejouable à l'identique n'est pas défendable devant un contrôle.

**Objectif d'architecture** : passer d'une application qui produit un avis à un système qui produit une **décision traçable**, avec des règles approuvées, datées, et un dossier dont chaque étape est attribuable à une personne.

---

## 1. Vue d'ensemble

```
                    ┌──────────────────────────────────────────┐
   Agents ──SSO──▶  │  API (FastAPI)  — une seule porte         │
                    │  auth · rôles · périmètre · audit         │
                    └───────┬──────────────┬───────────────────┘
                            │              │
             ┌──────────────▼───┐   ┌──────▼──────────────────┐
             │ Dossier (état)   │   │ Moteur de règles        │
             │ machine à états  │   │ versionné + approuvé    │
             └──────┬───────────┘   └──────┬──────────────────┘
                    │                      │
        ┌───────────▼──────────┐  ┌────────▼─────────────┐
        │ Calculs déterministes│  │ Avis (optionnel)     │
        │ TEG · DTI · DSCR ·   │  │ règles seules, ou    │
        │ BFR · garanties      │  │ modèle validé        │
        └───────────┬──────────┘  └────────┬─────────────┘
                    │                      │
             ┌──────▼──────────────────────▼──────┐
             │ Décision humaine (délégation)      │
             └──────┬─────────────────────────────┘
                    │
        ┌───────────▼──────────────────────────────────────┐
        │ Journal d'audit immuable + snapshot du dossier    │
        └──────────────────────────────────────────────────┘
```

Trois règles non négociables :

1. **Aucune décision n'est prise par un composant non versionné.** Un avis de modèle de langage, s'il existe, est un **élément du dossier**, jamais la décision.
2. **Tout calcul est déterministe et reproductible.** Deux exécutions sur les mêmes entrées et la même version de règles donnent le même résultat au centime.
3. **Toute écriture est attribuée.** Aucune table métier n'accepte une ligne sans auteur et sans horodatage.

---

## 2. Modèle de données cible

### 2.1 Ce qui existe déjà et doit être conservé

Le schéma actuel couvre déjà plus que ce que l'audit ne le laissait croire : `customers` (avec champs personne morale), `customer_identification`, `customer_household`, `customer_employment`, `customer_income`, `customer_expenses`, `customer_liability`, `customer_asset`, `business_stakeholders`, `loan_applications`, `affordability_assessments` (+ scénarios de stress), `collaterals`, `credit_decisions`, `credit_scores`, `decision_rules`, `regulatory_usury_rates`, `loan_types`, `credit_rating_scale`, `sector_risk_reference`, `geographic_risk_reference`, `audit_logs`, `fraud_alerts`.

**Ne pas réécrire.** L'architecture cible est une **extension** : ajouter ce qui manque, corriger ce qui est faux, sans détruire ce qui fonctionne.

### 2.2 Tables à ajouter (par ordre de nécessité)

| Table | Rôle | Colonnes essentielles |
|---|---|---|
| `rule_versions` | Version approuvée d'un jeu de règles | `id`, `version_label`, `effective_from`, `effective_to`, `approved_by` (FK users), `approved_at`, `approval_reference`, `status` (`draft`/`approved`/`retired`), `checksum` |
| `rule_set_items` | Règles rattachées à une version | `rule_version_id`, `rule_code`, `threshold_value`, `unit`, `comparison_operator`, `segment`, `is_blocking`, `justification` |
| `application_rule_snapshots` | **Copie figée** des règles utilisées pour un dossier | `loan_application_id`, `rule_version_id`, `snapshot_json` (JSONB), `computed_at` |
| `financial_statements` (PM) | États financiers saisis | `customer_id`, `exercise_year`, `statement_type` (`bilan`/`resultat`/`annexe`), `currency`, `is_audited`, `source_document_id`, `data` (JSONB normalisé) |
| `financial_ratios` (PM) | Ratios calculés et **figés** | `financial_statement_id`, `ratio_code`, `value`, `definition_version` |
| `enterprise_rating` (PM) | Notation interne | `customer_id`, `rating_scale_id`, `grade`, `score`, `model_version`, `computed_at`, `decided_by` |
| `guarantees` | Garanties avec évaluation et décote | extension de `collaterals` : `guarantee_type`, `valuation_date`, `valuation_source`, `haircut_percent`, `eligible_value_fcfa`, `expiry_date` |
| `application_states` | Historique des transitions | `loan_application_id`, `from_state`, `to_state`, `actor_id`, `reason`, `occurred_at` |
| `delegation_matrix` | Qui décide jusqu'à quel montant | `role`, `segment`, `max_amount_fcfa`, `requires_committee_above`, `effective_from` |
| `kyc_checks` | Résultat des vérifications KYC/LBC-FT | `customer_id`, `check_type` (`identite`/`ppe`/`sanctions`/`origine_fonds`), `result`, `provider`, `performed_at`, `evidence_ref` |
| `bic_inquiries` | Consultations bureau d'information | `customer_id`, `provider`, `requested_at`, `response_code`, `raw_ref`, `expires_at` |
| `documents` | Pièces justificatives | `owner_type`, `owner_id`, `doc_type`, `storage_ref`, `hash_sha256`, `uploaded_by`, `uploaded_at`, `retention_until` |
| `model_registry` | Modèles et versions | `model_code`, `model_version`, `purpose`, `validated_by`, `validated_at`, `validation_report_ref`, `status` |

### 2.3 Corrections à apporter aux tables existantes

- `decision_rules` : **ajouter** `rule_version_id` (FK), et rendre le seuil **immuable** une fois la version approuvée. La table actuelle permet de modifier un seuil sans trace : c'est le défaut le plus grave du référentiel.
- `loan_applications` : ajouter `rule_version_id` (version appliquée), `state` (état courant explicite), `delegation_reference` (qui a tranché et à quel titre).
- `credit_decisions` : ajouter `decision_source` (`human` / `rule_engine` / `model`), `rule_version_id`, `model_version`, `supersedes_decision_id` (pour un refus représenté).
- `audit_logs` : ajouter `actor_ip`, `request_id`, `before_json`/`after_json`, et rendre la table **append-only** (révocation de `UPDATE`/`DELETE` pour le compte applicatif — `creditrisk_app` n'a déjà pas ces droits sur `public`, ce qui est un atout à conserver et à documenter).
- Toutes les tables métier : `created_by`, `updated_by`, contrainte `NOT NULL` sur `created_by`.

### 2.4 Contrainte de conception pour les personnes morales

Une entreprise n'est pas un particulier avec un `company_name`. Trois différences structurelles :

1. **Le revenu est une distribution, pas un montant.** Une entreprise a un chiffre d'affaires saisonnier, des marges variables. Le raisonnement se fait sur **plusieurs exercices**, pas sur une fiche de paie.
2. **Le risque est bilatéral.** Un crédit à une entreprise peut dépendre d'un donneur d'ordre unique, d'un dirigeant, d'une caution croisée. Le modèle doit porter les **liens** (dirigeants, sociétés liées, cautions).
3. **La garantie est centrale.** Sur une PME, la décision se joue souvent sur la qualité de la garantie et du dirigeant, pas sur les ratios seuls.

**Conséquence** : `financial_statements` sur **trois exercices minimum**, `business_stakeholders` exploité (pas seulement stocké), et une table de liens entre entreprises (`entity_links`) si un groupe existe.

---

## 3. Rôles, périmètre et délégations

### 3.1 Rôles (ce qui existe et ce qui doit changer)

| Rôle | Existe | Effet actuel | Effet cible |
|---|---|---|---|
| `analyst` | oui | saisit, instruit, décide **son** portefeuille | saisit et instruit **uniquement son portefeuille**, ne décide plus ses propres dossiers |
| `credit_committee` | oui | décide, vision globale | décide les dossiers au-delà du seuil de délégation, vision globale, **ne peut pas décider un dossier qu'il a saisi** |
| `compliance_officer` | oui | alertes KYC/LBC-FT, vision globale | idem + validation KYC bloquante avant instruction |
| `auditor` | oui | lecture seule | idem + accès aux **snapshots** de règles et aux journaux |
| `admin` | oui | tout | **administration technique seulement** : plus aucun droit de décision (à retirer explicitement) |
| `back_office` / `operations` | **non** | — | saisie du **suivi de remboursement** uniquement, jamais de la décision |
| `model_validator` | **non** | — | approuve une version de modèle ou de règles, ne décide aucun dossier |

**Point dur** : aujourd'hui `require_decision_role` autorise `admin` et `analyst`. Un administrateur qui peut décider est un défaut de contrôle interne, pas une commodité d'exploitation. Et un analyste qui décide est acceptable **seulement** dans la limite d'une délégation chiffrée et **jamais** sur un dossier qu'il a saisi (déjà corrigé par P0-4).

### 3.2 Délégations

La délégation doit être **une donnée**, pas une condition dans le code :

```
delegation_matrix(role, segment, max_amount_fcfa, requires_committee_above, effective_from)
```

Règle d'application, dans cet ordre :
1. Le montant demandé détermine la **juridiction** (qui peut décider).
2. Le rôle de l'acteur doit couvrir cette juridiction.
3. L'acteur ne doit pas être l'auteur du dossier (séparation des tâches).
4. Une dérogation exige un **rôle supérieur** et une **justification écrite** conservée.
5. Si aucune ligne ne couvre le montant, le dossier remonte au comité — **par défaut**, jamais par exception.

**Critère d'acceptation** : aucun dossier ne peut exister dans un état « décidé » sans qu'une ligne de `delegation_matrix` valide au jour de la décision explique qui avait le droit de le faire.

---

## 4. Machine à états d'un dossier

```
[brouillon] ──soumettre──▶ [en_instruction]
                                 │
             ┌───────────────────┼────────────────────┐
             ▼                   ▼                    ▼
      [kyc_bloque]        [complement_requis]   [instruit]
             │                   │                    │
             └──────lever────────┘                    │
                                                      ▼
                                            [en_attente_decision]
                                                      │
                     ┌────────────────┬───────────────┼──────────────┐
                     ▼                ▼               ▼              ▼
                [approuve]  [approuve_conditions]  [refuse]   [renvoye_comite]
                     │                │               │              │
                     └────────────────┴───────────────┘              │
                                      ▼                              │
                                  [decaisse] ◀───────────────────────┘
                                      │
                     ┌────────────────┼────────────────┐
                     ▼                ▼                ▼
              [en_cours]      [impaye_partiel]     [defaut]
                     │                │                │
                     └────────────────┴────────────────┘
                                      ▼
                            [clos] / [perte_actee]
```

Règles de transition :

| Transition | Autorisée à | Condition | Trace |
|---|---|---|---|
| `brouillon → en_instruction` | auteur du dossier | dossier complet (pièces, KYC) | horodatage, auteur |
| `en_instruction → kyc_bloque` | moteur | résultat KYC négatif | motif, référence de la vérification |
| `en_instruction → instruit` | moteur | tous les calculs exécutés, snapshot de règles figé | version de règles, empreinte des entrées |
| `instruit → en_attente_decision` | auteur | au moins un calcul d'endettement valide | — |
| `en_attente_decision → approuve/refuse` | délégataire **≠ auteur** | dans la limite de sa délégation | décision, justification, rôle |
| `approuve → decaisse` | back-office | conditions levées | qui, quand |
| `decaisse → en_cours/impaye/defaut` | back-office | mise à jour du statut de remboursement | source de l'information |
| `*→ *` interdit | — | toute transition non listée est **rejetée**, pas « tolérée » | tentative journalisée |

**Point critique pour l'avenir du modèle** : les états `en_cours`, `impaye_partiel`, `defaut` produisent les **résultats observés**. Aujourd'hui n'importe quel analyste peut modifier le suivi de remboursement. Dans l'architecture cible, seul le back-office écrit ces états, et chaque écriture porte sa source (fichier de rapprochement, saisie manuelle avec pièce). Sans cela, les futurs résultats d'apprentissage sont corrompus — et personne ne peut le prouver.

**Interdiction de transition** : une décision déjà prise ne peut pas être « réécrite ». Elle peut être **remplacée** par une nouvelle décision qui référence l'ancienne (`supersedes_decision_id`). L'historique reste complet.

---

## 5. Moteur de règles versionné et approuvé

### 5.1 Cycle de vie d'une version

```
draft ──soumettre──▶ en_revue ──approuver──▶ approved ──(date d'effet)──▶ active
                         │                                                  │
                         └──rejeter──▶ draft                    retirer──▶ retired
```

- Une version **approuvée** est **immuable** (interdiction d'`UPDATE` sur `rule_set_items` d'une version approuvée ; nouvelle version obligatoire).
- Une version porte : `approved_by`, `approved_at`, `approval_reference` (numéro de note ou de procès-verbal), `effective_from`.
- Deux versions ne peuvent pas être actives simultanément sur le même périmètre et le même segment.
- Chaque version porte une **empreinte** (checksum) recalculable : elle permet de prouver que les règles utilisées sont bien celles approuvées.

### 5.2 Snapshot par dossier

À l'instruction, l'outil copie les règles actives dans `application_rule_snapshots.snapshot_json`. Ce snapshot contient le seuil, l'unité, l'opérateur, le segment, la version, l'approbateur.

**Sans ce snapshot, la question « pourquoi ce dossier a-t-il été refusé en mars 2026 ? » n'a pas de réponse fiable** : les règles ayant changé, la réponse serait une reconstitution, pas une preuve.

### 5.3 Ce que le moteur doit produire

Pour chaque règle : `rule_code`, valeur observée, seuil, opérateur, résultat (`pass`/`fail`), caractère bloquant, message destiné à l'analyste. Le tout est stocké, pas seulement affiché.

### 5.4 Neutralisation immédiate à prévoir

La règle `PD_MAX = 0,20` compare un seuil présenté comme prudentiel à une « PD » produite par un modèle de langage. C'est **circulaire** : une sortie d'IA n'est pas une probabilité de défaut. Cette règle doit être désactivée (statut `draft`) tant qu'aucune PD calibrée n'existe. La conserver active donne une fausse apparence de rigueur quantitative.

---

## 6. Calcul du TEG (et du TAEG)

### 6.1 Ce qui est fait

Le calcul actuel (`app/services/pricing.py`) est correct sur le principe : mensualité constante sur le capital, puis taux mensuel `i` tel que la valeur actualisée des échéances égale le **net mis à disposition** (capital − frais − assurance), résolu par dichotomie (200 itérations, précision 1e-14), puis annualisation en taux effectif `((1+i)^12 − 1)`.

### 6.2 Ce qui doit être précisé avant un usage réel

| Point | Question | Décision à prendre |
|---|---|---|
| **Assurance** | Sur capital initial ou restant dû ? | Le mode doit être un **paramètre du produit**, pas une convention cachée. |
| **Frais** | Déduits du net versé, ou payés séparément ? | Les deux changent le TAEG ; il faut savoir lequel s'applique. |
| **Échéances irrégulières** | Différé, échéances dégressives, saisonnalité (PME agricoles) | La formule à mensualité constante ne suffit plus : passer à une résolution sur **flux datés** (XIRR). |
| **Arrondi** | Arrondi de la mensualité avant calcul du taux | L'arrondi doit être appliqué **avant** la résolution, sinon le taux obtenu ne correspond pas aux échéances réellement payées. |
| **Unités** | Taux en pourcentage ou en fraction | Erreur classique : un facteur 100 oublié fait passer un dossier de 16 % à 1 600 %. À tester explicitement. |
| **Plafond** | 14 % banque / 24 % SFD | Déjà en base (`regulatory_usury_rates`), mais **sans pièce justificative attachée**. Ajouter `source_document_id` et `published_date`. |

### 6.3 Formule cible (flux datés, cas général)

Rechercher `r` tel que :

```
Σ(k=1..n)  F_k / (1+r)^(t_k/365)  =  Net
```

où `F_k` est le flux payé par le client à la date `t_k` (échéance + assurance + frais payés par le client), et `Net` le montant réellement mis à disposition. Annualisation : `TAEG = (1+r)^(365/365) − 1`. Cette formulation couvre les échéances irrégulières et les différés, que la formule actuarielle mensuelle ne traite pas.

**Critère d'acceptation** : sur un jeu de 20 cas (mensualités constantes, différé, frais, assurance, taux zéro, durée 1 mois, durée 84 mois), le TAEG calculé est vérifié contre un calcul indépendant (tableur ou bibliothèque financière), écart ≤ 0,01 point.

---

## 7. Analyse financière des entreprises

### 7.1 Retraitements préalables (avant tout ratio)

Un ratio calculé sur des comptes non retraités est un chiffre faux. Retraitements minimaux à documenter :

- **Crédit-bail** : réintégrer les engagements hors bilan dans la dette.
- **Comptes courants d'associés** : les traiter comme dette ou comme fonds propres, mais **choisir et écrire** la convention.
- **Cautions et avals donnés** : les ajouter au risque, pas au bilan.
- **Chiffre d'affaires** : TTC ou HT ? Une confusion fausse tous les ratios de marge.
- **Saisonnalité** : comparer des périodes comparables, pas un semestre à une année.

### 7.2 Ratios cibles

| Ratio | Formule | Ce qu'il montre | Piège |
|---|---|---|---|
| **DSCR** (couverture du service de la dette) | `(EBE ou CAF) / (échéances de l'année + charges financières)` | Capacité à payer la dette **avec la trésorerie générée** | Un DSCR calculé sur le résultat net surestime la capacité ; utiliser un agrégat de trésorerie. |
| **Levier** | `dette financière nette / fonds propres` | Structure financière | Négatif si fonds propres négatifs : le ratio devient absurde, traiter le cas. |
| **Autonomie financière** | `fonds propres / total bilan` | Robustesse | Comparer au secteur, pas à une norme unique. |
| **BFR** | `(stocks + créances clients) − dettes fournisseurs` | Besoin de financement du cycle | Un BFR négatif (grande distribution) n'est pas une anomalie. |
| **BFR en jours de CA** | `BFR / CA × 360` | Intensité du besoin | Le CA doit être HT et sur la même période. |
| **Marge** | `résultat d'exploitation / CA` | Rentabilité opérationnelle | Vérifier la cohérence avec le secteur déclaré. |
| **Couverture des frais financiers** | `résultat d'exploitation / charges financières` | Soutenabilité de la dette existante | — |
| **Concentration clients** | `CA des 3 premiers clients / CA total` | Dépendance commerciale | Nécessite une donnée souvent indisponible : prévoir une **non-réponse** explicite, pas une valeur par défaut. |
| **Concentration fournisseurs** | idem | Dépendance amont | — |
| **Poids du principal donneur d'ordre** | `CA donneur d'ordre / CA total` | Risque de rupture | Fréquent en sous-traitance. |

### 7.3 Ce que l'outil doit refuser de faire

- **Ne pas produire de score global d'entreprise à partir de ratios pondérés inventés.** Un score interne sans historique de défaut est une opinion déguisée en mesure.
- **Ne pas afficher un « rating » à une entreprise** sur une échelle AAA/CCC sans méthode documentée. Une échelle interne (`credit_rating_scale`) est acceptable **si** elle est définie par la banque et si les grades sont reliés à des fréquences de défaut observées.
- **Ne pas comparer un DSCR à un seuil unique** sans distinguer les secteurs et la saisonnalité.

### 7.4 Garanties

| Élément | À stocker | Pourquoi |
|---|---|---|
| Type | hypothèque, nantissement, caution, garantie bancaire, assurance | Détermine l'éligibilité prudentielle |
| Valeur déclarée **et** valeur expertisée | deux champs distincts | Écart = signal |
| Date d'expertise | `valuation_date` | Une expertise de 2019 ne vaut pas une de 2026 |
| Décote | `haircut_percent` | Détermine la valeur retenue |
| Rang | 1er, 2e | Une hypothèque de 2e rang ne protège pas |
| Fin de validité | `expiry_date` | Garantie expirée = pas de garantie |
| **Valeur retenue** | `eligible_value_fcfa` | C'est **le seul** chiffre à utiliser dans un calcul de perte |

**Règle** : la valeur retenue doit être calculée par le système à partir de la valeur expertisée et de la décote, **et non saisie**. Une valeur retenue saisie à la main n'est pas auditable.

---

## 8. Piste d'audit

### 8.1 Ce qui doit être tracé (au minimum)

| Événement | Contenu | Conservation |
|---|---|---|
| Connexion / échec de connexion | email, IP, résultat, horodatage | **déjà fait** (P0-1) |
| Création / modification d'un client | auteur, champs modifiés, avant/après | 1 ligne par modification |
| Création d'un dossier | auteur, version de règles | — |
| Instruction | entrées, version de règles, résultat de chaque règle | **snapshot** |
| Décision | décideur, rôle, délégation, justification | immuable |
| Changement de statut de remboursement | auteur, source, avant/après | — |
| Consultation d'un dossier sensible | qui, quand | utile en cas de fuite |
| Changement de règle / de modèle | avant/après, approbateur | immuable |
| Export / impression PDF | auteur, périmètre | — |

### 8.2 Exigences techniques

- **Append-only** : révocation de `UPDATE` et `DELETE` sur la table d'audit pour le compte applicatif.
- **Immuabilité vérifiable** : chaînage par empreinte (`previous_hash` + `hash`) ou scellement périodique.
- **Pas de donnée personnelle inutile dans le journal** : un journal qui contient le numéro de compte complet devient lui-même un fichier sensible.
- **Horodatage UTC** stocké, heure locale à l'affichage.
- **Corrélation** : un `request_id` par appel HTTP, propagé à toutes les lignes écrites.

**À noter** : le compte applicatif `creditrisk_app` n'a **aucun** droit de création sur `public` et les tables appartiennent à `postgres`. C'est une bonne pratique de moindre privilège à conserver ; il faut simplement lui accorder `INSERT`/`SELECT` sur la table d'audit, et **jamais** `UPDATE`/`DELETE`.

---

## 9. Sécurité

### 9.1 Corrigé (P0)

En-têtes HTTP (`nosniff`, `DENY`, `Referrer-Policy`, `COOP`, `Permissions-Policy`, `no-store`, HSTS en HTTPS), documentation OpenAPI fermée en production, CORS explicite et refus de `*` en production, verrouillage de connexion, message d'erreur non discriminant.

### 9.2 Restant, par ordre d'importance

| Sujet | État | Cible |
|---|---|---|
| **Jeton en `localStorage`** | vulnérable au XSS | cookie `HttpOnly` + `Secure` + `SameSite=Strict`, ou jeton en mémoire + rafraîchissement par cookie |
| **Pas de MFA** | — | TOTP pour tous les rôles décisionnaires ; exigence probable de la banque |
| **Pas d'expiration de session** | 60 min de validité du jeton | inactivité 15 min, révocation centralisée |
| **Pas de rotation de secret** | — | `JWT_SECRET_KEY` issu de l'environnement, refus de démarrer avec la valeur par défaut |
| **Pas de gestion des secrets** | `.env` en clair | coffre (Vault, ou secret d'orchestrateur) ; jamais dans l'image |
| **Pas d'audit des accès** | — | journaliser les consultations de dossiers |
| **Chiffrement au repos** | dépend de PostgreSQL | chiffrement disque + chiffrement des sauvegardes |
| **Antivirus sur les pièces jointes** | absent | scanner avant stockage |
| **Injection / validation** | Pydantic en entrée, requêtes paramétrées | conserver ; ajouter un test de non-régression |
| **Dépendances** | `npm audit` fait côté front | ajouter un audit Python (pip-audit) en CI |

### 9.3 Hébergement local (banque ou centre de données ivoirien)

- **Réseau** : segmentation, l'outil dans une zone applicative, base dans une zone données, pas d'exposition directe à Internet. Accès agents via le réseau bancaire.
- **TLS** : certificat interne, terminaison sur un reverse proxy (Nginx/Traefik), HSTS.
- **Base** : PostgreSQL 16, compte applicatif à privilèges minimaux (déjà le cas), un compte de migration distinct, sauvegardes chiffrées.
- **Aucune sortie Internet par défaut** : si un modèle externe est utilisé, la sortie est une exception documentée et limitée (voir mission 5).
- **Journalisation système** : conservée hors de l'application, sur un hôte distinct.

---

## 10. Intégrations

| Intégration | Besoin | Mode | Risque si absente |
|---|---|---|---|
| **Annuaire (LDAP/AD)** | authentification unique, désactivation automatique au départ d'un agent | LDAP bind ou SAML/OIDC | comptes orphelins = accès persistant |
| **Bureau d'information sur le crédit / centrale des risques** | historique de crédit du client | API ou fichier, selon le fournisseur | décision sur information incomplète |
| **KYC / LBC-FT** | identité, PPE, sanctions, origine des fonds | API fournisseur ou contrôle manuel tracé | octroi sans vérification obligatoire |
| **Système central (core banking)** | décaissement, suivi de remboursement | export/import planifié, jamais d'écriture synchrone | données de résultat observé non fiables |
| **Gestion documentaire** | pièces justificatives | stockage référencé, empreinte SHA-256 | dossier non probant |
| **Messagerie** | notifications de décision | SMTP interne | — |

**Principe** : aucune intégration synchrone bloquante avec le système central. Un core banking indisponible ne doit pas empêcher l'instruction ; il doit différer le décaissement.

---

## 11. Exploitation

| Sujet | Cible minimale |
|---|---|
| **Environnements** | développement / recette / production, **données séparées**, jamais de copie de production en développement sans anonymisation |
| **Migrations** | outil dédié (Alembic) ; le dépôt doit contenir le **schéma complet** — c'est aujourd'hui le principal manque (aucun script de création de schéma) |
| **CI** | tests + `pip-audit` + `npm audit` + build front, à chaque commit |
| **Sauvegardes** | quotidiennes, chiffrées, test de restauration **trimestriel** documenté |
| **Supervision** | disponibilité, latence, taux d'erreur, files d'attente ; alerte sur échec de connexion anormal |
| **Journalisation** | centralisée, rétention définie, accès restreint |
| **Runbook** | procédure d'incident, de restauration, de retour arrière |
| **Documentation** | procédure d'installation vérifiée sur une machine vierge, par une personne qui ne connaît pas le projet |

---

## 12. Écart entre l'existant et la cible — ce qu'il faut réellement faire

| Bloc | Existant | À faire | Effort |
|---|---|---|---|
| Machine à états | `status` en texte, transitions libres | états explicites, transitions contrôlées, historique | 3–5 j |
| Moteur de règles | 6 règles modifiables en base, sans version | versions approuvées, snapshots, immuabilité | 5–8 j |
| TEG | actuariel mensuel | flux datés (XIRR), paramètres produit, cas de test | 3–4 j |
| Personnes morales | champs présents, pas d'analyse | états financiers, ratios, garanties, notation interne **définie par la banque** | 15–25 j |
| Délégations | rôle uniquement, pas de montant | `delegation_matrix` appliquée | 3–4 j |
| Audit | journal simple | append-only, chaînage, `request_id`, export | 3–5 j |
| Sécurité | en-têtes, verrouillage | cookies, MFA, secrets, rotation | 8–12 j |
| Schéma / migrations | **absent** | script de création complet + Alembic | 2–3 j |
| CI / sauvegardes | absents | pipeline + procédure testée | 3–5 j |
| Intégrations | aucune | annuaire d'abord, BIC ensuite | 5–10 j |

**Total réaliste pour un pilote défendable** : 2 à 3 mois à temps plein, sans compter la validation par la banque (qui n'est pas du ressort du développeur).

---

## 13. Les trois décisions d'architecture à faire valider par la banque

1. **Les seuils appartiennent à la banque, pas à l'outil.** Toute valeur par défaut livrée doit être marquée `draft` et refusée en production tant qu'elle n'est pas approuvée.
2. **Aucun score d'entreprise sans méthode validée.** Mieux vaut un outil qui affiche des ratios et refuse de conclure, qu'un outil qui affiche une note inventée.
3. **Le suivi de remboursement est une donnée de résultat, pas une donnée de travail.** Il doit être écrit par un rôle dédié, avec une source, sinon le futur modèle apprend sur des données fausses.
