# Livrable 12 — Règles métier

**Projet** : CreditRisk AI.
**Date** : 6 décembre 2026.
**Étape couverte** : 2.14.

**Source de vérité** : `backend/app/referentiel/business_rules_pm_2026_1.json`
(code `PM-2026.1`) et les services associés. Le référentiel est marqué
`hypotheses_a_valider`, sans approbateur : ces valeurs **ne sont pas** une
politique de crédit approuvée.

---

## 1. Paramètres par segment

| Segment | DTI max | PTI max | Reste à vivre minimum | Revenu retenu |
|---|---|---|---|---|
| Salarié (public/privé) | 0,40 | 0,33 | 70 000 FCFA + 30 000 / personne à charge | Net |
| Indépendant | 0,33 | 0,25 | idem | Moyenne 12 mois HT × 0,70 |
| Convention employeur | 0,45 | 0,35 | idem | Net |

**Ancienneté indépendant** : 36 mois minimum.

---

## 2. Règles d'éligibilité et de politique

Légende : **B** bloquant, **S** signalement.

### 2.1 Personne physique — statut et résidence

| Code | Règle | Seuil | Type |
|---|---|---|---|
| `AGE_MIN` | Âge minimum à la souscription | ≥ 21 ans | B |
| `AGE_MAX` | Âge maximum (souscription / échéance) | ≤ 62 ans / 65 ans à l'échéance | B |
| `RESIDENT_IVOIRIEN` | Résidence fiscale | Côte d'Ivoire | B |
| `TITRE_SEJOUR_VALIDITE` | Titre de séjour (étranger) | > durée du prêt, min. 12 mois | B |

### 2.2 Emploi et revenus

| Code | Règle | Seuil | Type |
|---|---|---|---|
| `SALAIRE_DOMICILIÉ_3MOIS` | Salaire domicilié | ≥ 3 mois | B |
| `ANCIENNETE_CDI_12MOIS` | Ancienneté CDI | ≥ 12 mois | B |
| `ANCIENNETE_FONCTIONNAIRE_6MOIS` | Fonctionnaire titularisé | ≥ 6 mois | B |
| `CDD_COVERAGE_PRET` | CDD couvre la durée du prêt | oui | B |
| `REVENU_POSITIF` | Revenu mensuel | > 0 | B (R06) |

### 2.3 Incidents et engagements

| Code | Règle | Seuil | Type |
|---|---|---|---|
| `DEFAUT_PAIEMENT_90J` | Défaut de paiement | retard ≥ 90 j | B |
| `RETARD_<30_JOURS_UNE_FOIS_SANS_12MOIS` | Retard mineur toléré | < 30 j, 1 fois / 12 mois | S |
| `MEMOIRE_24MOIS_INCIDENT_REGULARISE` | Effacement d'un incident régularisé | ≤ 24 mois | S |
| `ENGAGEMENT_MAX_3` | Crédits en cours | ≤ 3 (sauf regroupement) | B |
| `INCIDENTS_MAX` | Incidents non résolus | ≤ 3 | S |

### 2.4 Produits

| Code | Produit | Plafond | Durée | Autre |
|---|---|---|---|---|
| `PRODUIT_CONSOMMATION` | Consommation | 5 000 000 FCFA | ≤ 60 mois | — |
| `PRODUIT_AUTOMOBILE` | Automobile | 10 000 000 FCFA | ≤ 84 mois | Apport ≥ 20 % |
| `PRODUIT_AVANCE_SALAIRE` | Avance sur salaire | 500 000 FCFA | ≤ 30 jours | 1 à 5 paies |
| `PRODUIT_DECOUVERTE` | Découvert | 500 000 FCFA | ≤ 30 jours | Commission journalière |

### 2.5 Personne morale

| Code | Règle | Seuil | Type |
|---|---|---|---|
| `DSCR_MIN` | Couverture du service de la dette | ≥ 1,25 | B |
| `DETTE_NETTE_EBITDA_MAX` | Levier net | ≤ 4,0 | B |
| `FONDS_PROPRES_BILAN_MIN` | Autonomie financière | ≥ 20 % | B |
| `CONCENTRATION_CLIENTS_MAX` | Trois premiers clients | ≤ 50 % du CA | B |
| `ANCIENNETE_MIN_MOIS` | Ancienneté de l'entreprise | ≥ 24 mois | B |

### 2.6 Règles transverses

| Code | Règle | Seuil | Type |
|---|---|---|---|
| `DTI_MAX` | Taux d'endettement | ≤ 0,33 (0,40 / 0,45 selon segment) | B |
| `PD_MAX` | Probabilité de défaut | ≤ 0,20 | **Inactive** |
| `TAEG_USURY` | TAEG vs plafond | ≤ 14 % banque / 24 % SFD | B |

**Note importante** : `PD_MAX` est inactive (`actif: false`) tant qu'aucune PD
calibrée n'existe. La réactiver sans modèle serait une faute de conception.

---

## 3. Calculs

### 3.1 Taux d'endettement (DTI)

```
DTI = (échéances des crédits en cours + nouvelle échéance) / revenu mensuel net retenu
```

- Revenus variables : moyenne 12 mois × 0,70.
- Le seuil dépend du segment (0,33 / 0,40 / 0,45).
- Une dérogation ne peut dépasser le seuil que de **10 points**.

### 3.2 Poids de l'échéance (PTI)

```
PTI = nouvelle échéance / revenu mensuel net retenu
```

### 3.3 Reste à vivre

```
Reste à vivre = revenu net − charges déclarées − échéances
Plancher = 70 000 FCFA + 30 000 FCFA × nombre de personnes à charge
```

Si le reste à vivre est inférieur au plancher, la règle est bloquante (R02).

### 3.4 Taux effectif global (TEG/TAEG)

Principe actuel : mensualité constante sur le capital, puis taux mensuel `i`
tel que la valeur actualisée des échéances égale le **net mis à disposition**
(capital − frais − assurance), résolu par dichotomie, annualisé en taux
effectif.

**Limite** : les flux irréguliers (différé, échéances dégressives) nécessitent
une résolution sur flux datés (XIRR). À ajouter avant le pilote.

**Contrôle** : le TAEG est comparé au plafond `regulatory_usury_rates`
(14 % banques, 24 % SFD). Un dépassement produit un refus 422 à la création et
un blocage 409 au décaissement.

### 3.5 Ratios PM

| Ratio | Formule | Seuil |
|---|---|---|
| DSCR | (EBE ou CAF) / (échéances + charges financières) | ≥ 1,25 |
| Levier net | dette financière nette / fonds propres | ≤ 4 |
| Autonomie | fonds propres / total bilan | ≥ 20 % |
| Concentration | CA des 3 premiers clients / CA total | ≤ 50 % |
| Ancienneté | mois depuis la création | ≥ 24 |

**Retraitements** : crédit-bail réintégré, comptes courants d'associés
qualifiés, cautions hors bilan, CA HT, périodes comparables.

---

## 4. Moteur de décision — 9 étapes

| # | Étape | Ce qu'elle fait | Sortie |
|---|---|---|---|
| 1 | KYC | Vérifie identité, pièces, PPE, sanctions | Blocage si KYC bloquant |
| 2 | Fraude | Règles de cohérence et signaux | Alerte |
| 3 | BIC | Consulte l'historique de crédit (simulé) | Incidents, engagements |
| 4 | Revenus / charges | Vérifie et agrège | Revenu retenu |
| 5 | Capacité | DTI, PTI, reste à vivre, stress | Résultat |
| 6 | Scoring | Score et niveau (non décisionnel) | Indicateur |
| 7 | Garanties | Valeur, décote, validité | Valeur retenue |
| 8 | Politique | Applique le référentiel | Pass / fail par règle |
| 9 | Décision | Agrège et propose | Revue humaine |

Chaque étape est journalisée dans `decision_engine_steps` (statut, détail,
horodatage).

**Ce que le moteur ne fait pas** : il ne décide pas. Il produit des règles
passées/échouées et une recommandation qui doit être confirmée par un humain.

---

## 5. Dérogations

| Règle | Valeur |
|---|---|
| Motif | ≥ 20 caractères |
| Écart maximal de DTI | 10 points |
| Demandeur ≠ approbateur | Oui |
| TAEG conforme exigé | Oui |
| Statut du dossier autorisé | Limité aux états d'instruction |
| Rôles demandeurs | analyst, supervisor, pme_director, credit_committee, risques |
| Rôles approbateurs | supervisor, credit_committee, risques |

Une dérogation ne supprime jamais une règle : elle la contourne de façon
tracée, pour un dossier et un motif.

---

## 6. Codes de refus

| Code | Libellé |
|---|---|
| R01 | Endettement excessif (DTI > seuil) |
| R02 | Reste à vivre insuffisant |
| R03 | Incident de paiement |
| R04 | Ancienneté insuffisante |
| R05 | Dossier incomplet |
| R06 | Salaire inférieur au minimum requis |
| R07 | Âge en dehors de la fourchette |
| R08 | Résidence non justifiée |
| R09 | Titre de séjour expiré ou invalide |
| R10 | Trop de crédits en cours |
| R11 | Décision hors délégation de signature |
| R12 | Double validation non obtenue |
| R13 | Dossier en instance contentieuse |
| R14 | Montant hors plage de tarification |

Un refus sans code valide est rejeté par l'API (422).

---

## 7. Gouvernance des règles

```
brouillon → en_revue → approuvée → active → retirée
```

| Règle de gouvernance | Application |
|---|---|
| Une version doit être approuvée par un rôle distinct de l'auteur | Contrôle serveur |
| Une version approuvée est immuable | Nouvelle version obligatoire |
| Chaque dossier fige la carte `rule_code → version` | Instantané |
| Une décision manuelle reprend la trace de la dernière décision automatique | Traçabilité |
| Une seule version active par règle | Contrainte et contrôle |
| `admin` ne peut pas créer de version | Test dédié |

**État actuel** : le référentiel livré est en `hypotheses_a_valider`, sans
approbateur. Il doit être approuvé par le comité de crédit de la banque avant
tout usage réel.

---

## 8. Cas limites et comportements attendus

| Cas | Comportement |
|---|---|
| Revenu nul ou négatif | Refus R06 |
| CDD plus court que le prêt | Refus (règle bloquante) |
| Étranger sans titre valable | Refus R09 |
| Plus de 3 crédits en cours | Refus R10, sauf regroupement |
| Dossier incomplet | Statut `incomplet`, pas de décision |
| Pièce obligatoire expirée | Analyse non fiable, blocage |
| KYC bloquant | Décision impossible |
| TAEG > plafond | Refus 422 / blocage 409 |
| Garantie expirée | Valeur retenue nulle |
| Dossier déjà décidé | Réécriture interdite, nouvelle décision référencée |

---

## 9. À valider par la banque

1. Les seuils DTI, PTI et reste à vivre.
2. Le barème du reste à vivre par personne à charge.
3. La liste des produits, plafonds et durées.
4. La définition du défaut (90 jours) et la mémoire des incidents.
5. La grille de délégation par montant.
6. Les règles PM (DSCR, levier, autonomie, concentration).
7. L'usage du score dans le dossier (indicatif ou absent).
