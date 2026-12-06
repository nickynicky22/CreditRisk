# Livrable 5 — Arborescence

**Projet** : CreditRisk AI.
**Date** : 6 décembre 2026.
**Étape couverte** : 2.6.

Source : `frontend/src/App.tsx`, `frontend/src/components/Layout.tsx`.

---

## 1. Arborescence des routes

```
/                               Tableau de bord
├── /login                      Connexion (hors layout)
├── /customers                  Liste des clients
│   ├── /customers/new          Création (PP ou PM)
│   └── /customers/:id          Fiche client
│       ├── identité
│       ├── situation familiale
│       ├── situation professionnelle
│       ├── revenus / charges / engagements
│       ├── patrimoine
│       ├── documents
│       ├── analyse financière (PM)
│       ├── donneurs d'ordre (PM)
│       └── dirigeants (PM)
├── /loans                      Liste des demandes
│   ├── /loans/new              Nouvelle demande
│   └── /loans/:id              Détail du dossier
│       ├── synthèse
│       ├── 9 étapes du moteur
│       ├── règles et explications
│       ├── dérogations
│       ├── participants
│       ├── garanties
│       ├── historique
│       ├── décision (comité)
│       └── suivi de remboursement
├── /reports                    Rapports et indicateurs
├── /methodologie               Méthode et calculs
├── /admin/users                Comptes (admin uniquement)
└── *                           Redirection / 404
```

---

## 2. Navigation principale

| Entrée | Route | Visible pour |
|---|---|---|
| Tableau de bord | `/` | Tous les rôles authentifiés |
| Clients | `/customers` | Tous, contenu filtré par périmètre |
| Demandes | `/loans` | Tous, contenu filtré par périmètre |
| Méthode | `/methodologie` | Tous |
| Rapports | `/reports` | Tous sauf `back_office` |
| Comptes | `/admin/users` | `admin` uniquement |

**Adaptation au rôle** : le menu est calculé à partir de `role` dans
`Layout.tsx`. Un rôle sans droit sur une page ne voit pas l'entrée ; l'accès
direct par URL est refusé côté API (403), pas seulement masqué.

---

## 3. Composition des pages

### 3.1 Connexion (`/login`)

- Titre et sous-titre.
- Champ e-mail, champ mot de passe.
- Bouton « Se connecter ».
- Champ code TOTP si MFA requise.
- Message d'erreur unique.
- Aucun lien d'inscription publique en production.

### 3.2 Tableau de bord (`/`)

- En-tête : nom du produit, rôle, déconnexion.
- 4 indicateurs : dossiers en cours, décisions du mois, délai médian, taux
  d'accord.
- Répartition par statut.
- Derniers dossiers.
- Accès rapides : nouveau client, nouvelle demande.

### 3.3 Liste des clients (`/customers`)

- Barre de recherche (nom, identifiant, RCCM).
- Filtre personne physique / morale.
- Tableau paginé : nom, type, agence, statut, date.
- Bouton « Nouveau client » (analyste uniquement).

### 3.4 Création client (`/customers/new`)

Formulaire en sections repliables, adapté au type :

| Personne physique | Personne morale |
|---|---|
| Identité | Identification entreprise |
| Situation familiale | Forme juridique, RCCM, DGI |
| Situation professionnelle | Secteur, effectif, ancienneté |
| Revenus | États financiers |
| Charges | Donneurs d'ordre |
| Engagements | Dirigeants |
| Patrimoine | Garanties |

### 3.5 Fiche client (`/customers/:id`)

- Bandeau : nom, type, agence, statut de complétude.
- Onglets : synthèse, identité, revenus, documents, analyse PM.
- Actions : modifier, créer une demande, exporter (rôles habilités).

### 3.6 Liste des demandes (`/loans`)

- Filtres : statut, produit, agence, période.
- Tableau : client, montant, produit, statut, analyste, date.
- Indicateur de dossiers en attente de décision.

### 3.7 Détail du dossier (`/loans/:id`)

- Bandeau : client, montant, produit, statut, décideur.
- **CreditDNA** : anneaux DTI / PTI / LTI / FOIR / PD (densité normalisée).
- Onglets : synthèse, étapes, règles, dérogations, participants, garanties,
  historique, décision, suivi.
- Panneau de décision visible seulement pour les rôles habilités et le statut
  `manual_review`.

### 3.8 Rapports (`/reports`)

- Sélecteur de période.
- Indicateurs trimestriels, concordance, équité.
- Export XLSX / PDF des états mensuels.
- Qualité des données.

### 3.9 Méthode (`/methodologie`)

- Définitions : DTI, PTI, reste à vivre, TEG, DSCR.
- Formules et sources.
- Ce que l'outil ne fait pas (PD non calibrée, pas d'IA décisionnelle).

### 3.10 Comptes (`/admin/users`)

- Tableau des comptes : e-mail, rôle, agence, état, MFA.
- Création et modification.
- Aucun accès aux dossiers.

---

## 4. Règles de navigation

| Règle | Comportement |
|---|---|
| Authentification requise | Toute route hors `/login` redirige vers `/login` |
| Rôle sans droit | Entrée absente du menu, accès direct refusé par l'API |
| Session expirée | Redirection vers `/login` au premier 401 |
| Route inconnue | Page 404 avec retour au tableau de bord |
| Lien profond | Conservé après connexion si la route est autorisée |
| Mobile | Navigation repliée, tableau défilant horizontalement |

---

## 5. Cohérence URL / API

| Page | Route frontend | Ressource API |
|---|---|---|
| Clients | `/customers` | `/customers` |
| Fiche | `/customers/:id` | `/customers/{id}` |
| Demandes | `/loans` | `/loans` |
| Dossier | `/loans/:id` | `/loans/{id}` |
| Rapports | `/reports` | `/reporting/*`, `/lot4b/*` |
| Comptes | `/admin/users` | `/users` |

Les identifiants sont des UUID ; une URL avec un identifiant inconnu renvoie
404, jamais une page vide.
