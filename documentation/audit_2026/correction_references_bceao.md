# Correction des références BCEAO et réglementaires

Date : 27 novembre 2026.
Objet : liste des références qui peuvent être citées, celles qui ne le peuvent pas,
et formulation de remplacement. Aucune référence nouvelle n'est ajoutée ici : ce
document ne fait que reprendre, avec leurs étiquettes, les conclusions de
`01_verification_faits.md`.

Convention d'étiquetage conservée : **[Vérifié]**, **[À confirmer]**,
**[Hypothèse]**, **[Infirmé]**.

---

## 1. Références utilisables en l'état

| Référence | Étiquette | Ce qu'elle permet d'affirmer |
|---|---|---|
| **Décision n°19 du 29/12/2025 du Conseil des ministres de l'UMOA** fixant le taux de l'usure | **[Vérifié]** | « Le taux de l'usure pour les banques est fixé à quatorze pour cent (14 %) l'an. » |
| Page BCEAO « Taux d'usure pour les opérations de crédit des SFD dans la zone UMOA » | **[Vérifié]** | Plafond de **24,0 %** pour les établissements financiers / SFD. |
| **Loi n°2013-450 du 19 juin 2013** relative à la protection des données à caractère personnel | **[Vérifié]** | Texte en vigueur en 2026, art. 26 sur les transferts transfrontaliers. |
| **ARTCI**, autorité de contrôle | **[Vérifié]** | Délivre les autorisations de transfert visées dans les décisions de 2026. |
| **Décision n°013/24/06/2016/CM/UMOA** relative au dispositif prudentiel applicable aux établissements de crédit | **[Vérifié]** | Adoption du dispositif prudentiel Bâle II/III ; applicable au 1er janvier 2018. |
| Avis de la Commission bancaire **n°004-08-2016** relatif à ce dispositif | **[Vérifié]** | Référence complète à citer avec la décision ci-dessus. |

## 2. Références à ne pas citer

| Référence | Statut | Pourquoi | Remplacement |
|---|---|---|---|
| « Avis BCEAO n°007-12-2025 » | **[À confirmer]** — non retrouvé | Numéro non retrouvé nominativement. Citer un numéro faux devant un responsable conformité disqualifie le dossier. | « la décision n°19 du 29/12/2025 du Conseil des ministres de l'UMOA » |
| « Décret n°2015-79 » | **[À confirmer]** — non confirmé | Numéro non vérifié au Journal Officiel. | « le décret d'application de la loi n°2013-450 (référence à obtenir) » |
| « Circulaire n°003-2011/CB/C » (contrôle interne) | **[À confirmer]** — non retrouvée | Aucune source primaire consultée. | « les instructions de la Commission bancaire applicables au contrôle interne (à obtenir auprès de la banque) » |
| Entrée en vigueur du taux de 14 % au **1er juin 2026** | **[À confirmer]** | Date reprise de sources secondaires, non lue dans le texte. | « à la date d'entrée en vigueur prévue par la décision, à confirmer par la note de service de la banque » |
| Ancien plafond de **15 %** | **[À confirmer]** | Instrument et date de l'ancien taux non datés précisément. | ne pas mentionner l'historique |
| Usure calculée comme « taux moyen + marge » | **[À confirmer]** | Aucune source consultée ne décrit ce mécanisme pour 2026. | « plafond fixe par catégorie d'établissement » |
| Un texte UMOA encadrerait le **scoring** ou la décision automatisée | **[Infirmé — en l'état des recherches]** | Aucun texte identifié. | « aucun texte UMOA identifié n'impose ni n'interdit un scoring ; la contrainte est la maîtrise du risque et du contrôle interne » |

## 3. Points réglementaires non instruits

Ces points ne se règlent pas par recherche documentaire : ils se posent par écrit
à la banque, et le cas échéant à la Commission bancaire.

| Sujet | Étiquette | Conséquence pour le produit |
|---|---|---|
| Durées de conservation des données de crédit | **[À confirmer]** | Les durées codées (10 ans / 5 ans / 3 ans) sont des valeurs de travail, pas une obligation vérifiée. |
| Définition réglementaire du **défaut** (seuil d'impayé en jours) | **[À confirmer]** | Aucun modèle de défaut ne peut être calibré sans elle ; `defaut_90j` est une convention interne. |
| LBC-FT : identification, PPE, origine des fonds ; statut GAFI/GABAC du pays | **[À confirmer]** | Les champs PPE existent (`is_pep`) ; les obligations associées ne sont pas instruites. |
| Bureaux d'information sur le crédit / centrale des risques | **[À confirmer]** | Aucune consultation ni déclaration n'est branchée. |
| Externalisation vers un prestataire | **[À confirmer]** | Tout appel à un modèle externe est un transfert hors de Côte d'Ivoire, soumis à autorisation (loi n°2013-450, art. 26). |
| Décision entièrement automatisée / profilage | **[À confirmer]** | Aucun « droit à l'intervention humaine » au titre de la loi ivoirienne n'est confirmé ; l'exiger par conception reste la bonne pratique. |
| Articulation ARTCI / `autoritedeprotection.ci` | **[À confirmer]** | En pratique, l'ARTCI délivre les autorisations de transfert dans les documents de 2026. |

## 4. Formulation recommandée pour les documents du projet

Au lieu de « conformément à l'avis BCEAO n°007-12-2025 », écrire :

> Le plafond d'usure retenu est celui de la décision n°19 du 29 décembre 2025 du
> Conseil des ministres de l'UMOA (14 % pour les banques). La date d'entrée en
> vigueur et les modalités de calcul du TEG retenues par la banque restent à
> confirmer par note de service.

Au lieu de « conformément au décret n°2015-79 », écrire :

> Le traitement est soumis à la loi n°2013-450 du 19 juin 2013. Le régime
> applicable (déclaration ou autorisation) et le récépissé correspondant doivent
> être produits par la banque, déjà déclarante.

## 5. Règle de conduite

Une référence **[À confirmer]** ne doit apparaître que dans un document interne de
travail, jamais dans une présentation à une banque ou à un régulateur. Une
référence **[Hypothèse]** ne doit jamais servir d'argument réglementaire.
