# Journal du LOT 3B — Personnes morales : ratios et règles

Date : 4 novembre 2026.
Périmètre : analyse financière déterministe des personnes morales. **Aucune IA,
aucun score unique, aucune probabilité de défaut.** La décision reste humaine.

---

## 1. Fichiers créés ou modifiés

| Fichier | Rôle |
|---|---|
| `backend/app/referentiel/business_rules_pm_2026_1.json` | Référentiel versionné **PM-2026.1** : seuils, base de jours du BFR et conventions retenues. Aucun seuil n'est écrit dans le code. |
| `backend/app/services/business_referential.py` | Chargement, validation et empreinte SHA-256 du référentiel. Un ratio inconnu, un opérateur inconnu ou un seuil non fini sont refusés au chargement. |
| `backend/app/services/business_analysis.py` | Calcul pur en `Decimal` + chargement depuis la base. Ratios, règles, alertes, données manquantes, limites. |
| `backend/app/routers/customers.py` | `GET /customers/{customer_id}/business-analysis` (accès contrôlé par le périmètre du LOT 1.A). |
| `backend/tests/test_lot3b_ratios.py` | 11 tests : deux entreprises fictives calculées à la main + cas limites + référentiel. |
| `documentation/audit_2026/journal_lot3b.md` | Ce journal. |

Le référentiel est versionné avec le dépôt : le modifier exige un nouveau
fichier ou une nouvelle version, et l'analyse expose son empreinte SHA-256.
Ce n'est **pas** encore le workflow `rule_versions` / approbation en base décrit
au P1-1 de l'audit : voir §6.

---

## 2. Ratios et conventions

Tous les montants sont en FCFA. Tous les calculs sont en `Decimal` ; les valeurs
rendues par l'API sont des chaînes à précision fixe.

| Ratio | Formule | Convention A (retenue) | Convention B |
|---|---|---|---|
| **DSCR** — couverture du service de la dette | flux disponible / annuité totale | Flux = **EBE** (`ebitda_fcfa`) | Flux = **CAF simplifiée** = résultat net + dotations aux amortissements |
| **Dette financière nette / EBE** | (dettes financières − trésorerie) / EBE | convention unique | — |
| **Fonds propres / total du bilan** | fonds propres / total du bilan × 100 | convention unique | — |
| **BFR en jours de CA** | BFR / CA × 360 | BFR de **clôture** (stocks + créances − dettes fournisseurs) | BFR **moyen** (N et N-1) ; base 360 jours dans les deux cas |
| **Croissance du CA sur deux exercices** | — | **CAGR** : (CA_N / CA_N-2)^(1/2) − 1 | **Variation simple** : (CA_N − CA_N-2) / CA_N-2 |
| **Marge d'exploitation** | résultat d'exploitation / CA × 100 | convention unique | — |
| **Liquidité générale** | actifs courants / dettes fournisseurs | **Avec stocks** : (stocks + créances + trésorerie) / dettes fournisseurs | **Sans stocks** (liquidité immédiate) : (créances + trésorerie) / dettes fournisseurs |
| **Concentration des clients** | somme des parts de CA des 3 premiers clients | convention unique | — |
| **Couverture par les garanties** | Σ (valeur estimée × quotité) / montant demandé | **Toutes les garanties** | **Rang 1 seulement** |
| **Ancienneté** | mois entiers entre création et date d'analyse | convention unique | — |

Précisions de méthode :

- **Annuité totale** = annuité existante + annuité nouvelle.
  - Existante : somme des `installment_amount_fcfa` des `company_commitments`,
    supposées **mensuelles**, × 12.
  - Nouvelle : mensualité d'amortissement constante sur le montant, le taux
    nominal et la durée de la demande, **assurance incluse**, frais d'octroi
    exclus, × 12.
  - L'annuité contient déjà les intérêts : les charges financières ne sont
    **pas** ajoutées une seconde fois au dénominateur.
- **BFR** : le BFR moyen (convention B) n'est calculé que si l'exercice N-1 est
  présent et complet. La base de 360 jours suit
  `documentation/audit_2026/04_architecture_cible.md` §7.2.
- **Croissance** : N-2 doit être l'exercice `N − 2`, pas simplement le
  troisième exercice de la liste. Un exercice manquant rend la croissance non
  calculable.
- **Concentration** : si moins de trois clients sont renseignés, la valeur est
  une **borne inférieure**. La règle « au plus 50 % » n'échoue que si cette
  borne dépasse déjà 50 % ; sinon elle est `non_evaluable`.
- **Couverture** : les garanties sans valeur estimée ou sans quotité sont
  exclues et signalées ; la couverture est alors partielle (borne inférieure).
  Aucun frais de réalisation ni délai de vente n'est déduit.
- **Liquidité** : la part à court terme de la dette financière est absente du
  modèle ; le ratio ne vaut que si les dettes fournisseurs représentent le
  passif court terme.

---

## 3. Règles et seuils (référentiel PM-2026.1)

Statut du référentiel : `hypotheses_a_valider` — approuvé par personne. Les
valeurs sont celles fournies par la banque fictive, à titre d'hypothèses.

| Code | Seuil | Opérateur | Unité | Bloquant |
|---|---|---|---|---|
| `DSCR_MIN` | 1,25 | ≥ | ratio | oui |
| `DETTE_NETTE_EBITDA_MAX` | 4 | ≤ | ratio | oui |
| `FONDS_PROPRES_BILAN_MIN` | 20 | ≥ | pourcent | oui |
| `CONCENTRATION_CLIENTS_MAX` | 50 | ≤ | pourcent | oui |
| `ANCIENNETE_MIN_MOIS` | 24 | ≥ | mois | oui |

Chaque règle rend : code, libellé, ratio, opérateur, seuil, unité, valeur
observée, statut (`satisfaite`, `non_satisfaite`, `non_evaluable`), caractère
bloquant, justification et **version du référentiel**. Le DSCR expose en plus
le résultat des conventions A et B : une divergence entre EBE et CAF est
visible, pas masquée.

`overall_status` vaut `non_conforme` dès qu'une règle bloquante échoue,
`non_evaluable` si aucune n'échoue mais qu'au moins une ne peut pas conclure,
`conforme` sinon.

---

## 4. Aucune donnée complétée

- Un agrégat absent rend les ratios dépendants **non calculables** ; il n'est
  jamais remplacé par 0.
- Un exercice N-2 absent rend la croissance non calculable ; la liste des
  données manquantes le nomme.
- Aucun engagement existant enregistré : l'annuité existante est retenue à 0,
  mais l'analyse signale explicitement que « 0 engagement n'équivaut pas à une
  absence de dette ».
- Aucune nouvelle demande : le DSCR porte sur le seul service existant, et la
  limite est affichée.
- Une garantie incomplète est exclue et signalée ; la couverture devient
  partielle, jamais complétée par une valeur supposée.
- EBE nul ou négatif : le levier n'est pas calculé (pas de division par zéro,
  pas de ratio artificiellement énorme).

---

## 5. Tests

```bash
cd backend
venv/Scripts/python.exe -m pytest tests/test_lot3b_ratios.py -p no:warnings -q
→ 11 passed
venv/Scripts/python.exe -m pytest tests/test_lot3a_personnes_morales.py -p no:warnings -q
→ 10 passed
```

Les attendus sont écrits à la main dans le test, avec le détail de l'arithmétique
en commentaire (annuités, BFR, croissance, couverture, ancienneté). Le test
`test_les_seuils_viennent_du_referentiel_pas_du_code` recharge une copie du
référentiel avec un seuil DSCR de 3,00 : le même DSCR de 2,4349 passe avec le
référentiel livré et échoue avec la copie, ce qui prouve que le code ne porte
aucun seuil.

Cas limites couverts : EBE nul, EBE négatif, annuité nulle, exercice N-2
manquant, donnée de bilan absente, concentration partielle sous et au-dessus du
seuil.

---

## 6. Limites

1. **Référentiel versionné par fichier, pas encore approuvé en base.** Le
   fichier JSON est versionné avec le dépôt et son empreinte est exposée, mais
   le workflow `rule_versions` / `rule_set_items` / snapshot par dossier du
   P1-1 n'est pas implémenté. Le statut `hypotheses_a_valider` est affiché.
2. **Pas de snapshot ni de persistance des ratios.** L'analyse est calculée à
   la demande. Un dossier rouvert après changement de référentiel ne prouve
   pas, à lui seul, les ratios d'origine.
3. **Pas de comparaison sectorielle.** Le référentiel applique un seuil unique
   à toutes les PME ; l'architecture cible demande de distinguer secteur et
   saisonnalité.
4. **Fréquence des engagements supposée mensuelle.** Le modèle ne porte pas de
   fréquence d'échéance.
5. **Pas de retraitements.** Crédit-bail, comptes courants d'associés, cautions
   données, TVA/HT et saisonnalité ne sont pas retraités.
6. **Liquidité partielle.** La dette financière à court terme n'est pas isolée.
7. **Pas d'interface.** L'analyse est exposée par l'API uniquement ; aucun
   écran frontend n'a été ajouté dans ce lot.
8. **Aucune PD ni note.** C'est volontaire : aucun historique de défaut
   n'existe pour calibrer un score. Un score unique serait une opinion
   déguisée en mesure.

## 7. Arbitrages demandés

Les conventions A sont retenues par défaut dans le référentiel. Deux jeux de
définitions restent à trancher explicitement :

1. **Flux du DSCR** : EBE (A) ou CAF = résultat net + dotations (B) ?
2. **Autres conventions** : BFR de clôture (A) ou moyen (B) ; croissance CAGR
   (A) ou variation simple (B) ; liquidité avec stocks (A) ou immédiate (B) ;
   couverture par toutes les garanties (A) ou rang 1 seulement (B) ?

**Arbitrage du 4 novembre 2026** : les cinq conventions **A** sont retenues
(DSCR sur l'EBE, BFR de clôture sur 360 jours, croissance en CAGR, liquidité
avec stocks, couverture sur toutes les garanties). Les variantes B restent
calculées et affichées, mais ne pilotent pas les règles.

Changer une convention ne demande aucune modification de code : il suffit de
changer `conventions_retenues` dans une nouvelle version du référentiel.
