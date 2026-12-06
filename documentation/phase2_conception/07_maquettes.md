# Livrable 7 — Maquettes UI/UX

**Projet** : CreditRisk AI.
**Date** : 6 décembre 2026.
**Étape couverte** : 2.8.

Les maquettes haute fidélité sont **le frontend réel** (`frontend/`) et le
prototype statique `maquettes/prototype.html`. Ce document fixe les règles de
design pour que toute nouvelle page reste cohérente.

---

## 1. Direction artistique

**Intention** : édition suisse + banque privée + minimalisme. L'interface doit
évoquer un document technique de qualité, pas un tableau de bord SaaS.

| Principe | Traduction |
|---|---|
| Sobriété | Pas de dégradé, pas d'ombre portée, pas d'illustration décorative |
| Densité maîtrisée | Beaucoup d'information, peu d'ornement |
| Chiffre respecté | Police tabulaire, alignement à droite, unité visible |
| Hiérarchie par la règle | Traits fins, annotations, pas de cartes colorées |
| Accent rare | La terre cuite signale un point d'attention, jamais un décor |

Ce qu'on refuse : bleu « corporate », coins très arrondis, icônes
multicolores, animations ludiques, jauges circulaires classiques.

---

## 2. Palette

| Jeton | Valeur | Usage |
|---|---|---|
| `--color-ivory` | `#F4F1EA` | Fond général |
| `--color-ivory-raised` | `#FBFAF6` | Surfaces surélevées, en-tête |
| `--color-charcoal` | `#1A1A18` | Texte principal |
| `--color-mineral` | `#8C8B84` | Texte secondaire, libellés |
| `--color-mineral-light` | `#C9C7BC` | Grain de fond, séparateurs faibles |
| `--color-trust-green` | `#24493A` | Validation, risque faible |
| `--color-trust-green-light` | `#3A6B54` | Accent de validation |
| `--color-terracotta` | `#C1652F` | Alerte, risque élevé, accent rare |
| `--color-line` | `#DEDBCF` | Bordures, règles |
| `--color-risk-faible` | `#24493A` | Risque faible |
| `--color-risk-modere` | `#A8862F` | Risque modéré |
| `--color-risk-eleve` | `#C1652F` | Risque élevé |
| `--color-risk-tres-eleve` | `#8C3A2E` | Risque très élevé |

**Contraste** : charbon sur ivoire ≈ 15:1 ; minéral sur ivoire ≈ 3,3:1
(réservé aux textes ≥ 18 px ou aux libellés non essentiels). Toute information
critique utilise le charbon.

---

## 3. Typographie

| Rôle | Police | Graisses | Usage |
|---|---|---|---|
| Display | Space Grotesk | 400–700 | Titres, score, nom du produit |
| Interface | IBM Plex Sans | 300–700 | Texte courant, formulaires |
| Chiffres | IBM Plex Mono | 400–600 | Montants, ratios, dates, identifiants |

Règles :

- Chiffres en `font-variant-numeric: tabular-nums`.
- Montants suivis de `FCFA`, espace insécable.
- Libellés de sections en majuscules espacées (`tracking-widest`), 0,65 rem.
- Aucun texte justifié ; largeur de lecture ≤ 75 caractères.
- Titre d'écran : 1,5–2 rem ; titre de section : 0,9 rem ; corps : 0,9 rem.

---

## 4. Grille et espacements

| Élément | Valeur |
|---|---|
| Largeur de contenu | 1 024 px (`max-w-5xl`), centrée |
| Marge latérale | 40 px en desktop, 16 px en mobile |
| Échelle d'espacement | 4, 8, 12, 16, 24, 32, 48 px |
| Hauteur de ligne | 1,5 pour le texte, 1,2 pour les titres |
| Rayon | 0 à 2 px (angles francs) |
| Bordure | 1 px `--color-line` |

Le fond porte un grain très léger (points de 0,5 px tous les 22 px), qui
évoque le papier sans distraire.

---

## 5. Composants

### 5.1 En-tête

- Nom du produit + sous-titre en petites majuscules.
- Navigation en capitales espacées, soulignement de 2 px sur l'entrée active.
- Rôle affiché à droite, puis « Déconnexion » en lien souligné.

### 5.2 Annotation (`annotation-tag`)

Étiquette de statut ou de décision :

```
│ APPROUVÉ            bordure gauche 2,5 px, fond ivoire surélevé
```

Couleur héritée du statut : vert (approuvé), terre cuite (refusé), minéral
(en attente).

### 5.3 CreditDNA

Élément signature : cinq anneaux concentriques faits de petits traits, un par
ratio (DTI, PTI, LTI, FOIR, PD). La densité de chaque anneau reflète la valeur
normalisée. Aucune jauge ni camembert.

Règles : jamais plus de cinq anneaux ; légende explicite ; valeur numérique
toujours affichée à côté ; animation de respiration désactivable
(`prefers-reduced-motion`).

### 5.4 Indicateur (`StatCard`)

- Libellé en majuscules minérales.
- Valeur en display, tabulaire.
- Delta éventuel en mono, vert ou terre cuite.
- Pas d'icône décorative.

### 5.5 Tableau

- En-tête en majuscules 0,65 rem, minéral.
- Lignes séparées par 1 px, pas de zébrures.
- Montants alignés à droite, texte à gauche.
- Pagination en bas, compteur « Page x sur y ».
- Densité : 44 px de hauteur de ligne.

### 5.6 Formulaire

- Libellé au-dessus du champ, 0,75 rem.
- Champ 36 px de haut, bordure 1 px, fond ivoire surélevé.
- Erreur sous le champ, terre cuite, avec le texte du champ concerné.
- Sections repliables avec compteur de complétude.
- Bouton primaire : fond charbon, texte ivoire. Bouton secondaire : bordure.

### 5.7 Panneau de décision

- Toujours visible dans le dossier, jamais en modale.
- Choix radio, motif obligatoire, code de refus conditionnel.
- Liste de contrôles cochés avant enregistrement.
- Bouton unique « Enregistrer la décision ».

---

## 6. États

| État | Traitement |
|---|---|
| Vide | Phrase explicite + action (« Aucun client. Créer le premier. ») |
| Chargement | Squelette de ligne, pas de spinner plein écran |
| Erreur | Message en clair, action de reprise, identifiant de requête |
| Succès | Confirmation discrète, pas de toast envahissant |
| Donnée absente | « Non disponible », jamais `0` ni `—` sans explication |
| Non autorisé | 403 expliqué, pas de page blanche |

---

## 7. Accessibilité

| Exigence | Mise en œuvre |
|---|---|
| Contraste AA | Texte principal ≥ 4,5:1 |
| Clavier | Focus visible, ordre logique, pas de piège |
| Sémantique | Titres hiérarchisés, `label` associés |
| Couleur seule | Jamais : toujours un libellé ou un motif |
| Mouvement | Respect de `prefers-reduced-motion` |
| Zoom | Lisible à 200 % sans perte de fonction |
| Langue | `lang="fr"` sur le document |

---

## 8. Responsive

| Largeur | Comportement |
|---|---|
| ≥ 1 024 px | Grille complète, navigation horizontale |
| 768–1 023 px | Navigation condensée, tableaux défilants |
| < 768 px | Colonne unique, menu replié, priorité aux actions |

Le produit est conçu **desktop d'abord** : un analyste travaille sur un poste,
pas sur un téléphone. Le mobile reste consultable.

---

## 9. Écrans et intention

| Écran | Intention | Élément dominant |
|---|---|---|
| Connexion | Rassurer, cadrer | Titre + formulaire étroit |
| Tableau de bord | Situer en 5 secondes | Quatre chiffres + répartition |
| Liste clients | Retrouver vite | Recherche + tableau |
| Création client | Ne rien oublier | Sections + complétude |
| Détail dossier | Décider | CreditDNA + règles |
| Décision | Engager sa responsabilité | Contrôles + motif |
| Rapports | Prouver | Indicateurs + export |
| Méthode | Expliquer | Formules + limites |

---

## 10. Ce qui est volontairement absent

- Graphiques 3D, camemberts, jauges.
- Avatars et photos.
- Notifications push.
- Thème sombre (non demandé, coût de maintenance).
- Animations de transition entre pages.
- Bibliothèque de composants externe : les composants sont écrits dans le
  projet pour rester maîtrisés.

---

## 11. Références

- Jetons : `frontend/src/index.css`.
- Composants : `frontend/src/components/`.
- Maquette statique : `documentation/phase2_conception/maquettes/prototype.html`.
- Charte fonctionnelle : livrable 6 (wireframes) et livrable 5 (arborescence).
