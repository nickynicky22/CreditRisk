# CreditRisk AI — Frontend

Interface React pour la plateforme d'analyse de risque de crédit, alignée sur
le backend v2 (76 tables, moteur de décision en 9 étapes).

## Démarrage rapide

```bash
npm install
cp .env.example .env
# éditer .env si le backend ne tourne pas sur localhost:8000

npm run dev
```

Ouvre http://localhost:5173 — le backend (voir `backend/README.md`) doit tourner en parallèle.

## Structure

```
src/
├── App.tsx                    # routage (react-router-dom)
├── api/                        # appels HTTP vers le backend (axios)
│   ├── customers.ts             # personne physique / morale
│   ├── loans.ts                  # demandes + moteur de décision + comité
│   └── dashboard.ts
├── context/AuthContext.tsx      # JWT, rôle (5 rôles), connexion/déconnexion
├── types/index.ts               # types miroir exact des schémas Pydantic backend v2
├── components/
│   ├── CreditDNA.tsx             # élément signature : anneaux DTI/PTI/LTI/FOIR/PD
│   ├── AnnotationTag.tsx         # étiquette de statut/décision
│   ├── Layout.tsx, StatCard.tsx, RiskDonut.tsx
│   └── ProtectedRoute.tsx
├── pages/
│   ├── LoginPage.tsx
│   ├── DashboardPage.tsx
│   ├── CustomersListPage.tsx / CustomerNewPage.tsx   # formulaire complet (9 sections imbriquées)
│   ├── LoansListPage.tsx / LoanNewPage.tsx / LoanDetailPage.tsx
└── lib/formatters.ts            # FCFA, dates, libellés (13 statuts de décision)
```

## Design — thème "Empreinte de crédit"

Palette : ivoire `#F4F1EA`, charbon `#1A1A18`, minéral `#8C8B84`, vert de confiance
`#24493A`, terre cuite `#C1652F` (accent rare, réservé aux indicateurs). Aucun bleu,
aucun dégradé — direction "édition suisse + banque privée + minimalisme".

Typographies : `Space Grotesk` (chiffre du score), `IBM Plex Sans` (interface),
`IBM Plex Mono` (tous les chiffres — montants, ratios).

**Élément signature** : `CreditDNA.tsx` — 5 anneaux concentriques faits de petits
traits, un anneau par ratio (DTI, PTI, LTI, FOIR, PD), la densité de chaque anneau
reflète sa valeur normalisée. Remplace toute jauge/graphique classique.

## Rôles (5)

L'interface s'adapte au rôle du compte connecté (`useAuth()`) :
- **auditor** : lecture seule, aucun bouton de création/décision
- **analyst** / **admin** : créent clients et demandes de crédit
- **credit_committee** / **admin** (`isCommittee`) : seuls rôles pouvant trancher un
  dossier en `manual_review` (formulaire de décision visible uniquement sur
  `LoanDetailPage` quand `decision_status === 'manual_review'`)

## Formulaire client

`CustomerNewPage.tsx` bascule dynamiquement entre **personne physique** et
**personne morale** (entreprise) : les sections Situation familiale et Situation
professionnelle ne s'affichent que pour une personne physique ; les champs
RCCM/forme juridique/secteur n'apparaissent que pour une personne morale.

## Build de production

```bash
npm run build   # sortie dans dist/
npm run preview # pour tester le build localement
```
