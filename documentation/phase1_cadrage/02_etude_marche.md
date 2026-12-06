# Livrable 2 — Étude de marché

**Projet** : CreditRisk AI.
**Date** : 6 décembre 2026.
**Étape couverte** : 1.4 — identifier les concurrents, leurs forces et
faiblesses, et situer le produit.
**Convention** : toute donnée est suivie de sa source et de sa date. Les
chiffres marqués **[Hypothèse]** sont des ordres de grandeur de travail, pas
des faits de marché.

---

## 1. Méthode et limites

| Élément | Ce qui a été fait | Limite |
|---|---|---|
| Sources | Rapports BCEAO et Commission bancaire de l'UMOA, portails institutionnels ivoiriens, sites publics des éditeurs | Les rapports 2025 sont des publications de 2026, parfois partielles |
| Concurrents | Analyse de l'offre publique (sites, références, fonctionnalités annoncées) | **Aucun prix public** ; aucun entretien concurrent réalisé |
| Clients | Segmentation à partir des statistiques de place | **Aucun entretien acheteur** réalisé à ce jour (voir livrable 3) |
| Taille du marché | Calcul arithmétique à partir du nombre d'établissements | Dépend d'hypothèses de prix explicitement posées |

**Ce que cette étude ne prouve pas** : qu'une banque achètera. Elle établit
seulement que le marché existe, qu'il est concentré, et que la niche visée
n'est pas vide.

---

## 2. Cadrage macro

### 2.1 Le secteur bancaire de l'UMOA

| Indicateur | Valeur | Source |
|---|---|---|
| Établissements de crédit agréés (UEMOA, fin 2025) | **161** — 136 banques, 25 établissements financiers | BCEAO, *Rapport sur les conditions de banque dans l'UEMOA en 2025*, sept. 2026 |
| Emplois du système bancaire (fin 2025) | **70 157,6 Md FCFA** (+9,0 %) | Idem |
| Crédits à la clientèle nets de provisions (fin 2025) | **38 731,6 Md FCFA** (+5,5 %) | Direction générale du Trésor (France), note 2026, d'après Commission bancaire UMOA |
| Taux brut de dégradation du portefeuille (2025) | **9,1 %** (9,3 % en 2024) | BCEAO, conditions de banque 2025 |
| Groupes bancaires | **35 groupes**, 81,1 % des actifs | Trésor, 2026 |
| Ratio de solvabilité (2024) | 14,7 % (minimum 11,5 %) | Commission bancaire, rapport annuel 2024 |

**Lecture** : le marché est grand en encours, mais **petit en nombre
d'acheteurs** (161 établissements pour 8 pays). Toute stratégie commerciale
doit viser plusieurs pays ou un panier moyen élevé.

### 2.2 La Côte d'Ivoire, marché prioritaire

| Indicateur | Valeur | Source |
|---|---|---|
| Établissements de crédit (fin 2025) | **33** — 29 banques, 4 établissements financiers | BCEAO, conditions de banque 2025 ; Trésor 2026 |
| Part dans les actifs de l'Union | **37,9 %** | Trésor 2026 ; Capmad, sept. 2026 |
| Total bilan des établissements (fin 2025) | **31 198,6 Md FCFA** | Commission bancaire, via Capmad, sept. 2026 |
| Crédits à la clientèle (2024) | **13 311,6 Md FCFA** (12 026,2 en 2023) | Portail Économie ivoirienne, d'après Commission bancaire |
| Comptes bancaires (2024) | 7 744 745 (3 277 292 en 2017) | Idem |
| Taux de bancarisation strict (2025) | **37,1 %** (33,6 % en 2024) | BCEAO, rapport inclusion financière 2025 |
| Taux de bancarisation élargi (2025) | **50,2 %** | Idem |
| Concentration | Les 5 premiers prêteurs > 50 % des financements | Sika Finance via Capmad, 2026 |

**Lecture** : la Côte d'Ivoire concentre le marché, mais aussi les
concurrents. Les banques de taille moyenne (hors top 5) sont la cible
naturelle : elles subissent la concurrence des grandes banques sans avoir
leurs outils.

### 2.3 L'infrastructure de données de crédit

| Élément | Réalité | Source |
|---|---|---|
| BIC de l'UMOA | Opéré par **Creditinfo West Africa (Creditinfo Volo)**, supervisé par la BCEAO, actif depuis février 2016 | BCEAO ; Banque mondiale, rapport UEMOA 2023 |
| Couverture | **248 établissements participants sur 284** au 31 déc. 2025 : 151 établissements de crédit, 97 IMF | BCEAO, rapport annuel 2025 |
| Base | **19 747 111 clients** enregistrés : 401 637 personnes morales, 19 345 474 personnes physiques | Idem |
| Facturiers | 21 (eau, électricité, télécoms) dans 5 pays, dont 4 en Côte d'Ivoire | Idem |
| Centrale des risques | Gérée par la BCEAO, réservée aux établissements de crédit | Banque mondiale 2023 |
| Produits du BIC | Rapports de solvabilité, **modèles de scoring**, logiciels de gestion automatisée des prêts, détection de fraude | BCEAO, FAQ BIC |

**Conséquence produit** : le BIC vend déjà du scoring et des logiciels de
prêt. CreditRisk AI ne doit donc **pas** se positionner comme un bureau de
crédit ni comme un simple moteur de score. Sa place est **l'instruction et la
preuve**, entre le BIC et le core banking.

### 2.4 Le cadre réglementaire qui crée la demande

| Sujet | État | Effet sur le marché |
|---|---|---|
| Plafond d'usure | **14 % l'an pour les banques, 24 % pour les SFD** (Décision n°19 du 29/12/2025 ; entrée en vigueur au 1er juin 2026 **[À confirmer]**) | Oblige à contrôler le **TAEG** avec frais et assurance |
| Protection des données | Loi **n°2013-450** du 19 juin 2013, autorité **ARTCI** ; transfert à l'étranger soumis à un niveau de protection suffisant (art. 26) | Favorise l'hébergement local, défavorise les LLM étrangers |
| Dispositif prudentiel | **Décision n°013/24/06/2016/CM/UMOA**, applicable depuis 2018 | Impose maîtrise du risque et contrôle interne, pas un modèle particulier |
| Contrôle interne | Attentes de piste d'audit, de séparation des tâches et de rejouabilité | Cœur de la proposition de valeur |

**Point clé** : aucun texte UMOA identifié n'impose ni n'interdit un scoring.
La contrainte réelle est la **preuve** de maîtrise du risque. C'est un
argument plus solide qu'un argument « conformité » générique.

---

## 3. Segmentation du marché

| Segment | Nombre (UEMOA) | Besoin dominant | Attractivité |
|---|---|---|---|
| Grandes banques et groupes | 35 groupes, 81 % des actifs | Intégration au core banking, gouvernance groupe | **Faible** au démarrage : cycles longs, achats centralisés |
| Banques moyennes | ~60–80 établissements | Homogénéité, délai, preuve | **Forte** : décision locale, douleur réelle |
| Établissements financiers | 25 | Crédit conso, leasing, traçabilité | **Moyenne** : volumes plus faibles, produits spécifiques |
| IMF / SFD | 97 déclarant au BIC | Discipline de crédit, reporting bailleurs | **Moyenne** : budget limité, besoin de simplicité |
| Fintechs de crédit | Non chiffré | Vitesse, API | **Faible** : construisent souvent leur propre outil |

**Cible retenue (SAM)** : 60 à 80 banques et établissements financiers de
l'UEMOA, dont 20 à 25 en Côte d'Ivoire, instruisant du crédit à la
consommation et aux PME sans moteur de décision industrialisé.

---

## 4. Cartographie concurrentielle

### 4.1 Les quatre catégories de concurrents

| Catégorie | Acteurs identifiés | Ce qu'ils font | Force | Faiblesse exploitable |
|---|---|---|---|---|
| **Workflow de crédit spécialisé** | **EDANE SA / CREDITFLOW** (Abidjan) | Workflow de crédit, scoring, origination, connecté à Temenos T24, Sopra Amplitude, Flexcube ; 8 institutions équipées, UEMOA et CEMAC | Références, intégration core banking, ~30 ingénieurs | Positionnement orienté scoring et automatisation ; la preuve réglementaire et la rejouabilité ne sont pas mises en avant |
| **Scoring PME / données alternatives** | **SCORE360** (Abidjan) | Score PME en marque blanche, flux transactionnels, PI-SPI, fédéré, hébergement local | Discours « zéro donnée partagée », 8+ institutions, 8 pays | Dépend de la qualité des flux ; ne couvre pas l'instruction complète ni la décision humaine |
| **Bureau de crédit et données** | **Creditinfo West Africa** (BIC) | Rapports de solvabilité, scoring, logiciels de gestion de prêt | Infrastructure de place, 248 établissements, 19,7 M de clients | N'est pas l'outil d'instruction de la banque ; conflit d'intérêt si la banque veut sa propre politique |
| **Suites de gestion du crédit** | **Neovar ICM**, **Oze Originate**, modules des core banking (Temenos, Sopra, Oracle) | Cycle de vie complet, no-code, IA | Fonctionnalités larges, éditeurs établis | Coût et complexité de mise en œuvre ; l'IA est au centre, donc difficile à défendre devant un risque |
| **Le vrai concurrent** | **Excel, e-mail, papier** | Saisie manuelle, calculs locaux | Gratuit, connu, flexible | Aucune trace, aucun versionnement, erreurs de calcul |

### 4.2 Tableau comparatif sur les critères qui comptent pour la cible

| Critère | CreditRisk AI | EDANE / CREDITFLOW | SCORE360 | Creditinfo | Core banking |
|---|---|---|---|---|---|
| Instruction PP + PM dans un même dossier | **Oui** | Oui (workflow) | PM surtout | Non | Variable |
| Règles versionnées et approuvées | **Oui, natif** | Non documenté publiquement | Modèle, pas règles | Non | Non |
| Instantané de règles par dossier | **Oui** | Non documenté | Non | Non | Non |
| Décision humaine avec délégation | **Oui** | Oui | Non (score) | Non | Oui |
| Séparation des tâches | **Oui** | Non documenté | — | — | Variable |
| TEG/TAEG et plafond d'usure | **Oui** | Oui | Non | Non | Variable |
| Journal d'audit chaîné | **Oui** | Non documenté | Non | Non | Variable |
| Aucun modèle opaque dans la décision | **Oui, revendiqué** | Non | Modèle statistique | Modèle | Variable |
| Installable chez la banque | **Oui** | Oui | Oui (Raxio CI) | SaaS | Oui |
| Références chez les banques | **Aucune** | 8 institutions | 8+ institutions | 248 établissements | Nombreuses |

Les colonnes concurrentes reprennent **ce qui est publiquement annoncé** ;
l'absence de mention n'est pas une preuve d'absence. Toute affirmation
commerciale contraire doit être vérifiée avant d'être écrite dans une offre.

### 4.3 Forces et faiblesses des concurrents, en une phrase

- **EDANE** : le concurrent le plus direct et le plus crédible. Sa force est
  l'ancrage local et les connexions core banking ; sa faiblesse est un
  discours orienté performance du score, pas preuve de décision.
- **SCORE360** : excellent sur la donnée PME et la confidentialité ; ne
  couvre ni la politique de crédit de la banque, ni la décision, ni l'audit.
- **Creditinfo** : incontournable sur la donnée ; vend des briques, pas une
  politique de crédit propre à la banque.
- **Neovar / Oze / core banking** : couvrent large, mais imposent une suite,
  un budget et souvent une IA difficile à valider.
- **Excel** : le plus utilisé et le plus dangereux. C'est lui qu'il faut
  remplacer, pas les éditeurs.

---

## 5. Analyse des forces concurrentielles

| Force | Intensité | Justification |
|---|---|---|
| Pouvoir des acheteurs | **Élevée** | 33 acheteurs en Côte d'Ivoire, achats centralisés, cycles 9–18 mois |
| Menace de nouveaux entrants | **Moyenne** | Barrière technique faible, barrière de confiance et de références élevée |
| Produits de substitution | **Élevée** | Excel, modules core banking, prestations de conseil |
| Pouvoir des fournisseurs | **Faible** | Stack open source, pas de dépendance à un fournisseur unique |
| Rivalité | **Moyenne à élevée** | Deux acteurs locaux déjà installés, plus les suites internationales |

**Conclusion** : ce n'est pas un marché à conquérir par la vitesse, mais par
la **crédibilité**. Le produit doit être vendu avec une preuve, pas avec une
promesse.

---

## 6. Fenêtre d'opportunité

| Facteur favorable | Pourquoi maintenant |
|---|---|
| Nouveau plafond d'usure (14 %) | Les banques doivent recalculer le TAEG correctement ; beaucoup d'outils ne le font pas |
| Maturité du BIC | Les données existent ; il reste à les intégrer dans un dossier traçable |
| Pression du contrôle interne | Les superviseurs demandent des preuves, pas des scores |
| Rejet croissant des modèles opaques | Un outil sans IA décisionnelle devient un argument |
| Bancarisation en hausse (37,1 %) | Plus de dossiers à instruire, donc plus de coût unitaire à réduire |

| Facteur défavorable | Effet |
|---|---|
| Deux acteurs locaux déjà en place | Il faut se différencier, pas se substituer |
| Cycles de vente longs | Trésorerie à financer |
| Absence d'historique de crédit exploitable | Interdit de promettre un modèle statistique |
| Exigences ARTCI et hébergement | Coût et complexité de mise en conformité |
| Petite taille du marché | Nécessite plusieurs pays ou un panier moyen élevé |

---

## 7. Taille du marché (calcul explicite)

Hypothèses de prix **[Hypothèse — à valider]** : licence annuelle moyenne de
**12 M FCFA** par établissement, mise en œuvre de **4 M FCFA** la première
année.

| Niveau | Périmètre | Calcul | Valeur annuelle |
|---|---|---|---|
| **TAM** (théorique) | 161 établissements UEMOA | 161 × 12 M | **1,93 Md FCFA** (~2,9 M EUR) |
| **SAM** (atteignable) | 70 banques/EF ciblées | 70 × 12 M | **840 M FCFA** (~1,3 M EUR) |
| **SOM** (18 mois) | 2 à 3 clients | 3 × 12 M | **24–36 M FCFA** (~37–55 k EUR) |

**Lecture honnête** : c'est un marché de niche, pas un marché de masse. Pour
atteindre 100 M FCFA de revenu récurrent, il faut environ **8 clients**, soit
une part de 11 % du SAM. Cela suppose une présence commerciale dans au moins
trois pays et un panier moyen supérieur, ou une offre complémentaire
(conseil, audit, formation).

---

## 8. Positionnement retenu

> **CreditRisk AI est le poste d'instruction qui prouve la décision de crédit
> — pas celui qui la prédit.**

| Axe | Choix | Pourquoi |
|---|---|---|
| Segment | Banques moyennes et établissements financiers UEMOA | Décision locale, douleur réelle, accès possible |
| Produit | Instruction PP + PM, règles versionnées, audit | Là où les concurrents sont les plus faibles |
| Technologie | Installation chez la banque, stack maîtrisée | Exigence ARTCI et RSSI, argument de confiance |
| IA | Hors décision, optionnelle, désactivée par défaut | Différenciation par la sobriété |
| Prix | Licence annuelle + mise en œuvre | Adapté aux achats bancaires |
| Preuve | Démonstration de rejeu d'une décision | Ce que les autres montrent rarement |

---

## 9. Sources

1. BCEAO, *Rapport sur les conditions de banque dans l'UEMOA en 2025*, septembre 2026 — https://www.bceao.int/sites/default/files/2026-09/Rapport%20annuel%20Conditions%20de%20banque%20-%202025.pdf
2. BCEAO, *Rapport annuel sur la situation de l'inclusion financière dans l'UEMOA au titre de 2025*, octobre 2026 — https://www.bceao.int/sites/default/files/2026-10/Rapport_Annuel_Inclusion_Financiere_2025.pdf
3. BCEAO, *Rapport annuel 2025* (BIC, Creditinfo West Africa) — https://www.bceao.int/sites/default/files/2026-07/Rapport_Annuel_2025_BCEAO_vf.pdf
4. BCEAO, FAQ « Qu'est-ce qu'un Bureau d'Information sur le Crédit ? » — https://www.bceao.int/fr/faq?field_theme_faq_target_id=152
5. Commission bancaire de l'UMOA, *Rapport annuel 2024* — https://www.cb-umoa.org
6. Portail Économie ivoirienne, *Indicateurs du secteur bancaire* — https://www.economie-ivoirienne.ci/banques-et-finances/indicateurs-du-secteur-bancaire.html
7. Direction générale du Trésor (France), note sur le secteur bancaire de l'UMOA, septembre 2026 — https://www.tresor.economie.gouv.fr
8. Capmad, « Crédit en Côte d'Ivoire : comment les grandes banques captent l'essentiel du marché », 1er septembre 2026 — https://www.capmad.com
9. Banque mondiale, *UEMOA — systèmes d'information sur le crédit*, 2023 — https://documents1.worldbank.org
10. EDANE SA — https://edane.org
11. SCORE360 — https://score360.africa/fr
12. Creditinfo West Africa — https://creditinfo-uemoa.com
13. Neovar ICM — https://neovar.ai/fr/pages/icm
14. Oze Originate — https://getoze.com/fr/oze-originate

Les informations sur les concurrents sont datées de leur consultation
(décembre 2026) et peuvent évoluer.
