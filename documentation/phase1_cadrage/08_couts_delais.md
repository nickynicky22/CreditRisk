# Livrable 8 — Première estimation des coûts et délais

**Projet** : CreditRisk AI.
**Date** : 6 décembre 2026.
**Étapes couvertes** : 1.8 contraintes budgétaires, 1.10 modèle économique.

> **Avertissement** : ce document est une **estimation de travail**, pas un
> devis. Les taux journaliers, les prix de vente et les délais d'homologation
> sont des **[Hypothèses]** à confirmer. La conversion utilise la parité fixe
> 1 EUR = 655,957 FCFA.

---

## 1. Base de calcul

### 1.1 Taux journaliers retenus

Les fourchettes de salaires 2026 en Côte d'Ivoire pour les profils
informatiques vont d'environ 450 000 à 1 200 000 FCFA/mois pour un
développeur confirmé et de 1 200 000 à 2 500 000 FCFA/mois pour un senior
(sources : SIMOON CV 2026, Africarrières 2026, Erooamba 2026). Les taux
ci-dessous intègrent les charges et le temps non productif.

| Profil | Taux journalier **[Hypothèse]** | Base |
|---|---|---|
| Développeur confirmé | **55 000 FCFA/j** (~84 EUR) | 900 k FCFA/mois chargé ÷ 21,67 j |
| Développeur senior / architecte | **85 000 FCFA/j** (~130 EUR) | 1,4 M FCFA/mois chargé ÷ 21,67 j |
| Testeur / QA | **45 000 FCFA/j** (~69 EUR) | 750 k FCFA/mois chargé ÷ 21,67 j |
| Chef de projet / référent métier | **70 000 FCFA/j** (~107 EUR) | 1,15 M FCFA/mois chargé ÷ 21,67 j |

### 1.2 Autres hypothèses

| Élément | Valeur retenue | Commentaire |
|---|---|---|
| Journées facturables par mois | 21,67 | Base légale 40 h/semaine |
| Infrastructure (VM applicative, PostgreSQL, sauvegarde, supervision) | **250 000 FCFA/mois** | **[Hypothèse]** : cloud local ou centre de données ivoirien |
| Pentest externe | **3 500 000 FCFA** | **[Hypothèse]** : prestataire agréé, périmètre applicatif |
| Juridique, DPIA, contrats | **1 500 000 FCFA** | **[Hypothèse]** : conseil externe |
| Test de restauration | 2 j | Interne |
| Marge de sécurité | **15 %** sur l'effort de développement | Aléas classiques |

---

## 2. Coût déjà engagé (estimation)

Le dépôt ne contient pas de comptabilité analytique. L'estimation ci-dessous
est **reconstituée** à partir du périmètre livré (317 tests, 76 tables,
14 migrations, 51 fonctionnalités dont 36 livrées).

| Poste | Effort estimé | Coût |
|---|---|---|
| Conception, modèle de données, migrations | 25 j | 1 375 000 |
| Backend métier (moteur, règles, gouvernance) | 45 j | 2 475 000 |
| Frontend (11 pages, 5 rôles) | 20 j | 1 100 000 |
| Sécurité, audit, tests | 25 j | 1 375 000 |
| Documentation et recette | 15 j | 825 000 |
| **Total reconstitué** | **130 j** | **7 150 000 FCFA** (~10 900 EUR) |

Ce montant ne valorise pas le temps du fondateur ni le conseil métier
antérieur. Il sert uniquement à situer l'investissement déjà consenti.

---

## 3. Coût pour atteindre le MVP pilotable

### 3.1 Travaux restants

| Chantier | Détail | Effort | Coût |
|---|---|---|---|
| **Sécurité** | Antivirus pièces, secrets hors code, limitation de débit | 15 j dev + 3 j senior + 4 j QA | 1 260 000 |
| **Gouvernance** | TEG flux datés, machine à états, matrice de délégation | 14 j dev + 4 j senior + 4 j QA | 1 290 000 |
| **Import de fichier** | Reprise des dossiers, contrôle, journal | 10 j dev + 2 j senior + 3 j QA | 855 000 |
| **Recette et documentation** | 20 dossiers fictifs, guides, runbook | 8 j QA + 5 j métier | 710 000 |
| **Sous-total** | | **~68 j** | **4 115 000** |
| Marge 15 % | | | 617 000 |
| **Total travaux restants** | | | **4 732 000 FCFA** (~7 200 EUR) |

### 3.2 Pilote (12 semaines)

| Poste | Détail | Coût |
|---|---|---|
| Support développement | 20 j × 55 000 | 1 100 000 |
| Accompagnement métier et formation | 15 j × 70 000 | 1 050 000 |
| Recette et corrections | 6 j × 45 000 | 270 000 |
| Infrastructure (3 mois) | 3 × 250 000 | 750 000 |
| **Total pilote** | | **3 170 000 FCFA** (~4 800 EUR) |

### 3.3 Sécurité et conformité (ponctuel)

| Poste | Coût |
|---|---|
| Test d'intrusion | 3 500 000 |
| Juridique, DPIA, contrats, registre | 1 500 000 |
| **Total** | **5 000 000 FCFA** (~7 600 EUR) |

### 3.4 Infrastructure année 1

| Poste | Coût |
|---|---|
| Hébergement 12 mois (si porté par l'éditeur) | 3 000 000 |
| Sauvegarde et supervision | inclus |
| **Total** | **3 000 000 FCFA** (~4 600 EUR) |

### 3.5 Synthèse jusqu'à la fin du pilote

| Bloc | Coût FCFA | Équivalent EUR |
|---|---|---|
| Construction déjà réalisée (reconstituée) | 7 150 000 | 10 900 |
| Travaux restants | 4 732 000 | 7 200 |
| Pilote | 3 170 000 | 4 800 |
| Sécurité et conformité | 5 000 000 | 7 600 |
| Infrastructure année 1 | 3 000 000 | 4 600 |
| **Total** | **23 052 000** | **35 100** |

**Besoin de financement à mobiliser** : environ **16 M FCFA** (hors coût déjà
engagé), soit **24 000 EUR**, à porter à **19 M FCFA** avec une marge de
trésorerie de 20 %.

---

## 4. Coûts récurrents après le pilote

| Poste | Annuel | Commentaire |
|---|---|---|
| Infrastructure par client | 3 000 000 | Si hébergée par l'éditeur ; nulle si la banque héberge |
| Support (0,3 ETP) | 3 000 000 | Canal unique, heures ouvrées |
| Maintenance et correctifs | 1 500 000 | 15 à 20 % de la valeur de construction |
| Pentest annuel | 2 500 000 | **[Hypothèse]** |
| Outils, licences, divers | 1 000 000 | |
| **Total par client** | **~4 500 000 à 7 500 000** | Selon hébergement |

### 4.1 Structure fixe minimale

| Poste | Annuel |
|---|---|
| 1 développeur à temps plein | 12 100 000 |
| 0,5 chef de projet / métier | 7 700 000 |
| Administration, comptabilité, divers | 1 000 000 |
| **Total coûts fixes** | **20 800 000 FCFA/an** (~31 700 EUR) |

---

## 5. Modèle économique

### 5.1 Trois scénarios de prix

| Scénario | Prix | Revenu pour 1 client | Revenu pour 3 clients | Adéquation |
|---|---|---|---|---|
| **A. Licence annuelle + mise en œuvre** (recommandé) | 12 M FCFA/an + 5 M la 1re année | 17 M la 1re année, 12 M ensuite | 36 M/an | Adapté aux achats bancaires, revenu prévisible |
| **B. Abonnement par utilisateur** | 60 000 FCFA/utilisateur/mois | 14,4 M/an (20 utilisateurs) | 43,2 M/an | Démarrage plus facile, plafonné par l'effectif |
| **C. À l'usage** | 2 000 FCFA/dossier | 6 M/an (3 000 dossiers) | 18 M/an | Aligné sur la valeur, revenu imprévisible |

### 5.2 Économie unitaire — scénario A

| Élément | Montant |
|---|---|
| Revenu annuel par client | 12 000 000 |
| Coût direct (support + infra) | 4 500 000 |
| **Marge brute** | **7 500 000 (62 %)** |
| Coûts fixes annuels | 20 800 000 |
| **Point d'équilibre** | **3 clients** (2,8 arrondi) |

### 5.3 Trajectoire de revenu

| Année | Clients | Revenu récurrent | Revenu mise en œuvre | Total | Résultat simplifié |
|---|---|---|---|---|---|
| 1 (pilote) | 1 | 6 000 000 (moitié d'année) | 5 000 000 | 11 000 000 | −10 000 000 |
| 2 | 3 | 36 000 000 | 5 000 000 | 41 000 000 | +12 000 000 |
| 3 | 5 | 60 000 000 | 5 000 000 | 65 000 000 | +27 000 000 |

**[Hypothèses]** : conversion d'un pilote sur deux, pas d'augmentation
d'effectif avant 5 clients, pas de coût commercial séparé. Ces hypothèses
sont optimistes et doivent être testées.

### 5.4 Ce qui peut casser le modèle

| Risque | Effet |
|---|---|
| Prix négocié à 8 M FCFA | Point d'équilibre à 4–5 clients |
| Exigence d'intégration core banking | +20 à 40 j par client, marge divisée |
| Hébergement imposé chez la banque | Perte du revenu d'infrastructure, mais coût évité |
| Cycle de vente > 12 mois | Trésorerie insuffisante |
| Exigence de références | Premier client difficile à signer |

---

## 6. Délais

### 6.1 Chemin critique

| Semaine | Activité | Dépendance |
|---|---|---|
| S1–S3 | 10 à 15 entretiens de validation | Accès aux banques |
| S1–S2 | Dossier RSSI et ARTCI engagé | Banque |
| S3–S6 | Sécurité et gouvernance | Aucune |
| S6–S7 | Import, recette, documentation | Politique de crédit |
| S7–S10 | Pentest et corrections | Prestataire |
| S8–S16 | Homologation | RSSI, banque |
| S10–S22 | Pilote 12 semaines | Autorisation, données |
| S22–S24 | Bilan et décision | Mesures |

**Durée totale** : **6 à 8 mois** du go à la décision post-pilote.
**Durée technique** : 8 à 10 semaines de développement avant le pilote.

### 6.2 Ce qui allonge réellement

| Cause | Délai supplémentaire |
|---|---|
| Politique de crédit non fournie | +2 à 6 semaines |
| Récépissé ARTCI | +4 à 12 semaines **[Hypothèse]** |
| Homologation sécurité | +4 à 8 semaines |
| Disponibilité des analystes pour la recette | +2 à 4 semaines |
| Corrections issues du pentest | +1 à 3 semaines |

---

## 7. Sensibilité

| Variable | Variation | Effet sur le total |
|---|---|---|
| Effort de développement | +30 % | +1,4 M FCFA |
| Pentest | 5 M au lieu de 3,5 M | +1,5 M FCFA |
| Pilote prolongé à 24 semaines | +12 semaines | +1,6 M FCFA |
| Infrastructure | 400 k/mois au lieu de 250 k | +1,8 M FCFA/an |
| Prix de licence | 8 M au lieu de 12 M | Point d'équilibre à 4–5 clients |
| Conversion pilote | 1 sur 3 au lieu de 1 sur 2 | Année 2 à 2 clients, résultat négatif |

**Fourchette réaliste du coût jusqu'à la fin du pilote** :
**20 à 28 M FCFA** (30 000 à 43 000 EUR).

---

## 8. Ce que cette estimation n'inclut pas

| Poste exclu | Pourquoi | Ordre de grandeur |
|---|---|---|
| Temps interne de la banque | Non chiffrable sans elle | 20 à 40 j de référent métier |
| Infrastructure côté banque | Souvent existante | 0 à 5 M FCFA |
| Homologation et audit interne banque | Processus interne | Non facturé |
| Frais de déplacement et commerciaux | À ajouter si multi-pays | 1 à 3 M FCFA/an |
| Conseil juridique ivoirien | Au-delà du forfait | 1 à 3 M FCFA |
| Certification (ISO 27001, SOC 2) | Non nécessaire au pilote | 10 à 25 M FCFA |
| Développement du modèle statistique | Impossible sans données | Non chiffrable |
| Support 24/7 | Non requis au pilote | +2 à 4 M FCFA/an |

---

## 9. Recommandation budgétaire

| Décision | Montant |
|---|---|
| Enveloppe pour fermer le MVP et piloter | **16 M FCFA** (24 000 EUR) |
| Réserve de trésorerie (20 %) | 3 M FCFA |
| **Total à mobiliser** | **19 M FCFA** (~29 000 EUR) |
| Seuil de décision après pilote | 1 client signé ou 2 pilotes engagés |
| Prix plancher acceptable | **10 M FCFA/an** en licence |

**Condition de bon sens** : ne pas recruter avant le premier client signé.
Le projet peut être mené à 1,5 ETP jusqu'au pilote.

---

## 10. Sources utilisées pour les ordres de grandeur

- SIMOON CV, *Salaire informaticien Côte d'Ivoire 2026* — https://simoon-cv.com/cote-d-ivoire/blog/salaire-informaticien-cote-d-ivoire-2026
- Africarrières, *Compétences numériques et tech en Côte d'Ivoire*, 2026 — https://africarrieres.com/index.php/cote-divoire/fr/guide/decouvrir/competences-numeriques
- Erooamba, *Salaires tech en Côte d'Ivoire 2026* — https://erooamba.com/posts/meilleures-entreprises-informatique-cote-ivoire-2026
- Maasil, *Outsourcing to Côte d'Ivoire*, 2026 (SMIG 75 000 FCFA, parité EUR/FCFA) — https://maasil-inc.com/en/outsourcing-ivory-coast

Les prix de vente, les coûts d'infrastructure et les délais d'homologation
sont des hypothèses internes, non des données de marché.
