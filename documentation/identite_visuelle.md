# Identité visuelle — CreditRisk

## 1. Analyse du projet

**Métier** : instruction du risque de crédit pour personnes physiques et morales — collecte du dossier, KYC, capacité de remboursement, scoring par règles, décision humaine tracée, suivi des résultats observés, gouvernance des règles.

**Utilisateurs** : analyste, superviseur, direction PME, comité de crédit, back-office, conformité, audit. Rôles à permissions différenciées, souvent multi-écrans et longues sessions.

**Écrans existants** : connexion (classique + démo), tableau de bord, liste et fiche client, création client, liste et détail de demande, création de demande, rapports, notifications, compte utilisateur, administration des comptes, méthode et documentation du scoring.

## 2. Logo

**Idée et symbole** : un monogramme « CR » dont le C est un arc de trajectoire (la courbe de risque maîtrisée) et le R est un tracé vertical terminé par une coche (la décision validée). L'espace négatif entre les deux lettres forme une flèche ascendante discrète. Aucun bouclier ni cadenas.

**Formes**
- Monogramme seul (carré, favicon, avatar).
- Version horizontale : monogramme + mot « CreditRisk » + sous-titre « Analyse de risque de crédit ».
- Version verticale : monogramme au-dessus du mot.
- Carré : monogramme centré sur fond plein.
- Favicon : monogramme simplifié à 16–32 px, traits épaissis.

**Déclinaisons** : couleur (teal sur ivoire), monochrome noir, monochrome blanc (sur fond sombre), version foncée (ivoire sur teal).

**Palette**
| Rôle | Nom | Hex |
|---|---|---|
| Fond principal | Ivoire | `#F7F3EC` |
| Surface surélevée | Blanc cassé | `#FFFFFF` |
| Encre principale | Ardoise | `#1C1B18` |
| Texte secondaire | Taupe | `#6B6558` |
| Ligne / bordure | Sable | `#D9D3C5` |
| Accent principal | Teal profond | `#0E4F4F` |
| Accent secondaire | Or doux | `#B8860B` |
| Risque faible | Vert forêt | `#2F5D46` |
| Risque modéré | Ambre | `#A8862F` |
| Risque élevé | Terracotta | `#A63D2F` |
| Risque très élevé | Bordeaux | `#7A2E2A` |

**Règles d'usage** : marges minimales autour du logo = hauteur du monogramme ; ne pas déformer, ne pas changer les couleurs, ne pas ajouter d'ombre portée, ne pas placer sur un fond chargé.

## 3. Images et illustrations

Les visuels définitifs sont livrés en PNG sources retravaillés et optimisés
dans `frontend/public/images/` : WebP prioritaire et PNG de repli, servis via
le composant `Illustration` (`<picture>` + `<img>`). Les anciens SVG
placeholders de `frontend/public/illustrations/` et l'ancien favicon violet
ont été supprimés.

| # | Fichier | Rôle | Dimensions / poids WebP | Emplacement dans l'interface |
|---|---|---|---|---|
| 1 | `logo-creditrisk.webp/.png` | Logo principal (monogramme CR teal/or + « CreditRisk » + sous-titre), marges blanches recadrées | 602 × 454, ~14 Ko | En-tête (`Layout.tsx`), page de connexion et MFA (`LoginPage.tsx`) |
| 2 | `bandeau-tableau-de-bord.webp/.png` | Bandeau abstrait « CREDITRISK // TABLEAU DE BORD », décoratif | 1280 × 549, ~49 Ko | Haut du tableau de bord (`DashboardPage.tsx`), vues profil et legacy |
| 3 | `schema-capacite-remboursement.webp/.png` | Schéma revenus / charges / reste à vivre | 960 × 710, ~45 Ko | Section capacité de remboursement d'une demande (`LoanDetailPage.tsx`) |
| 4 | `schema-methodologie-scoring.webp/.png` | Schéma données → règles → décision | 960 × 578, ~40 Ko | Page « Fiche de la méthode » (`MethodPage.tsx`) |
| 5 | `erreur-404.webp/.png` | Illustration 404 | 600 × 593, ~19 Ko | Page introuvable (`NotFoundPage.tsx`, route `*`) |
| 6 | `etat-vide-demandes.webp/.png` | Presse-papier avec courbe et loupe, état vide des demandes | 600 × 547, ~22 Ko | Tableau vide de la liste des demandes (`LoansListPage.tsx`) |
| 7 | `etat-vide-clients.webp/.png` | Pochette de documents ouverte, état vide « clients » | 600 × 600, ~18 Ko | Tableau vide de la liste clients (`CustomersListPage.tsx`) et pièces justificatives vides (`CustomerDetailPage.tsx`) |
| 8 | `favicon-32.png` / `icone-creditrisk-180.png` | Monogramme CR seul, recadré en carré | 32 × 32 (1,5 Ko) / 180 × 180 (16 Ko) | Favicon et icône Apple dans `frontend/index.html` |
| 9 | `onboarding-illustration.png` | Aide contextuelle / onboarding (scène de bureau) | — | À générer plus tard, aucune utilisation prévue pour l'instant |

### Accessibilité et responsive

- Le logo porte un `alt` explicite (« CreditRisk — analyse de risque de crédit »)
et sert de titre de page sur la connexion.
- Le bandeau du tableau de bord et l'illustration d'état vide des demandes sont
décoratifs (`alt=""`, `aria-hidden="true"`), car le texte environnant porte
l'information.
- Les schémas pédagogiques ont un `alt` qui résume leur contenu ; la 404 a un
`alt` descriptif.
- Chargement : `loading="eager"` pour le logo, le bandeau et les schémas
au-dessus de la ligne de flottaison ; `loading="lazy"` pour les schémas plus
bas et les états vides.
- Cadrage : `object-contain` pour les logos et schémas (aucune déformation),
`object-cover` pour le bandeau (recadrage centré), conteneurs `rounded-sm`,
bordure sable et ombre douce (`shadow-sm`), largeur maximale bornée pour
éviter tout débordement sur mobile.

## 4. Application de la refonte

Refonte appliquée dans l'interface React/Tailwind : nouvelle page de connexion,
navigation, tableau de bord, listes, fiches, décision, rapports. Priorité à la
lisibilité, aux contrastes (WCAG AA), au responsive et à la cohérence avec les
composants existants. Aucune fonctionnalité supprimée.

### Ce qui reste à intégrer

- Image 9 (`onboarding-illustration`) : à générer plus tard si un écran
d'onboarding ou d'aide contextuelle est ajouté.