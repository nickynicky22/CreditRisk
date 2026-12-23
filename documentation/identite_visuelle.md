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

| # | Image | Rôle | Style / composition / couleurs / format | Production |
|---|---|---|---|---|
| 1 | `hero-connexion.svg` | En-tête de la page de connexion | Composition géométrique abstraite (arcs, grille fine) en teal et or sur ivoire ; format 16:9 | SVG par l'agent |
| 2 | `empty-clients.svg` | État vide liste clients | Illustration linéaire d'un dossier ouvert, tons taupe et sable ; format carré | SVG par l'agent |
| 3 | `empty-loans.svg` | État vide liste demandes | Illustration linéaire d'une courbe de risque, tons taupe ; format carré | SVG par l'agent |
| 4 | `error-404.svg` | Page d'erreur | Composition minimale avec un chiffre et une ligne brisée ; format carré | SVG par l'agent |
| 5 | `scoring-pedagogy.svg` | Aide contextuelle scoring | Schéma linéaire des étapes du scoring (données → règles → décision) ; format 4:3 | SVG par l'agent |
| 6 | `capacity-pedagogy.svg` | Aide capacité de remboursement | Schéma revenus / charges / reste à vivre ; format 4:3 | SVG par l'agent |
| 7 | `dashboard-header.svg` | En-tête tableau de bord | Bandeau abstrait avec grille et accents teal/or ; format 21:9 | SVG par l'agent |
| 8 | `onboarding-illustration.png` | Aide contextuelle / onboarding | Illustration plus riche (scène de bureau, tons chauds) ; format 4:3 | À générer plus tard |

Images à produire en SVG : 1 à 7. Image 8 à générer plus tard.

## 4. Application de la refonte

Refonte appliquée dans l'interface React/Tailwind : nouvelle page de connexion, navigation, tableau de bord, listes, fiches, décision, rapports. Priorité à la lisibilité, aux contrastes (WCAG AA), au responsive et à la cohérence avec les composants existants. Aucune fonctionnalité supprimée.