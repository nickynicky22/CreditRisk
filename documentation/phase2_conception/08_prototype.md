# Livrable 8 — Prototype

**Projet** : CreditRisk AI.
**Date** : 6 décembre 2026.
**Étape couverte** : 2.9.

---

## 1. Deux niveaux de prototype

| Niveau | Objet | Emplacement | Statut |
|---|---|---|---|
| **Prototype fonctionnel** | L'application réelle, avec backend et base | `frontend/` + `backend/` | Existant, testé |
| **Prototype de démonstration** | Maquette interactive statique, sans serveur | `maquettes/prototype.html` | Livré avec ce dossier |

Le prototype HTML sert à **présenter la conception** (navigation, hiérarchie,
états) sans installer PostgreSQL ni lancer l'API. Il ne remplace pas
l'application : aucune donnée n'y est calculée.

---

## 2. Prototype de démonstration

### 2.1 Ouverture

```
documentation/phase2_conception/maquettes/prototype.html
```

Double-clic dans l'explorateur, ou ouverture dans un navigateur. Fichier
autonome : aucune dépendance, aucun réseau, aucune donnée réelle.

### 2.2 Écrans

| # | Écran | Contenu |
|---|---|---|
| 1 | Connexion | Formulaire, mention de journalisation |
| 2 | Tableau de bord | Quatre indicateurs, répartition, derniers dossiers |
| 3 | Clients | Recherche, filtre, tableau paginé |
| 4 | Dossier | Bandeau, ratios, règles évaluées, points d'attention |
| 5 | Décision | Choix, motif, code de refus, contrôles de séparation |
| 6 | Audit | Historique, chaîne vérifiée, version appliquée |

### 2.3 Interactions

- Navigation par le menu (les six écrans).
- Bascule **Wireframe / Maquette** : la même structure, avec ou sans la
  charte graphique.
- Sélection d'un dossier dans le tableau pour ouvrir sa fiche.
- Choix de décision qui affiche le champ « code de refus » si « Refuser ».
- Aucune sauvegarde : un rechargement remet les données fictives.

### 2.4 Données

Les données sont **fictives** et signalées comme telles : noms, montants,
ratios. Aucun nom de client réel, aucun identifiant réel. Les valeurs sont
cohérentes entre écrans pour que la démonstration tienne.

### 2.5 Ce que le prototype ne prouve pas

- Il ne calcule pas le TEG, le DTI ou les règles.
- Il n'applique pas les permissions.
- Il ne persiste rien.
- Il ne remplace pas la recette sur l'application réelle.

---

## 3. Scénario de démonstration (15 minutes)

| Minute | Action | Message |
|---|---|---|
| 0–1 | Écran de connexion | Un accès nominatif, journalisé |
| 1–3 | Tableau de bord | Volumes, délais, décisions |
| 3–5 | Clients | Recherche, complétude, pièces |
| 5–9 | Dossier PME | Ratios, règles, version de référentiel |
| 9–12 | Décision | Séparation des tâches, motif obligatoire |
| 12–14 | Audit | Rejeu, chaîne, instantané |
| 14–15 | Limites | Pas de PD inventée, pas d'IA décisionnelle |

**Règle** : ne jamais montrer un chiffre qui ne serait pas calculable par
l'application réelle.

---

## 4. Prototype fonctionnel (application)

### 4.1 Démarrage

```bash
# Base et backend
cd backend
python -m venv venv
venv/Scripts/activate
pip install -r requirements.txt
python -m alembic upgrade head
uvicorn app.main:app --reload

# Interface
cd frontend
npm install
npm run dev
```

Interface : `http://localhost:5173`. API : `http://localhost:8000`.

### 4.2 Comptes de démonstration

Les comptes se créent via `POST /users` avec un rôle `admin`, puis les autres
rôles. Aucun mot de passe de démonstration n'est versionné dans le dépôt.

### 4.3 Jeu de recette

Le dossier `backend/tests/` contient les scénarios. Le rejeu du jeu de recette
est exposé par `POST /lot4b/recipe/replay` et vérifie la cohérence des attendus
avec la version du référentiel.

---

## 5. Écarts entre prototype et application

| Élément | Prototype HTML | Application |
|---|---|---|
| Calculs | Simulés | Déterministes, testés |
| Permissions | Illustrées | Appliquées côté API |
| Persistance | Aucune | PostgreSQL |
| Pièces | Non | Stockage contrôlé |
| Audit | Affiché | Chaîné et non modifiable |
| MFA | Non | TOTP |

Ces écarts sont normaux : le prototype sert à valider la conception, pas la
sécurité.

---

## 6. Critères de validation du prototype

| Critère | Question |
|---|---|
| Compréhension | Un analyste comprend-il l'écran en moins de 10 secondes ? |
| Hiérarchie | L'action principale est-elle évidente ? |
| Confiance | Les chiffres et leurs sources sont-ils lisibles ? |
| Décision | Les contrôles de séparation sont-ils compréhensibles ? |
| Limites | Les absences (PD, IA) sont-elles explicites ? |

Le prototype doit être testé avec 3 à 5 utilisateurs avant d'être considéré
comme validé. **Ce test n'a pas encore été réalisé** (voir livrable 3 de la
phase 1).
