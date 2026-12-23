# CreditRisk

Application web d'instruction du risque de crédit pour personnes physiques et
personnes morales : collecte du dossier, KYC, capacité de remboursement,
scoring par règles, décision humaine tracée, suivi des résultats observés et
gouvernance des règles.

**Essayez la démonstration** : sur la page de connexion, cliquez sur
« Accès rapide à la démo ». Aucun identifiant, aucune donnée personnelle.
Les données affichées sont fictives et isolées.

![Page de connexion avec les trois accès](documentation/captures/01_connexion.png)

## Les trois accès

| Accès | Pour qui | Fonctionnement |
| --- | --- | --- |
| **Se connecter** | Utilisateurs réels | Email, mot de passe, MFA pour les rôles privilégiés, sessions serveur |
| **Accès rapide à la démo** | Visiteurs | Un clic, compte de démonstration dédié, tableau de bord immédiat |

Les deux modes de démo reposent sur un schéma PostgreSQL propre au visiteur,
supprimé à la sortie ou à l'expiration (30 min d'inactivité, 120 min au total).
Les actions sensibles (comptes, mots de passe, pièces jointes, emails) sont
refusées côté serveur. Voir [`documentation/mode_demo.md`](documentation/mode_demo.md).

![Tableau de bord en compte démo](documentation/captures/02_compte_demo.png)
![Liste des clients fictifs](documentation/captures/03_clients.png)

## Fonctionnalités

- **Clients** : personnes physiques et morales, KYC, fiche détaillée, pièces.
- **Demandes de crédit** : saisie complète, TEG et contrôle d'usure, capacité de
  remboursement, garanties, scoring et politique de crédit par règles versionnées.
- **Décision** : rôles et périmètres (analyste, superviseur, direction PME, comité,
  back-office, conformité, audit), séparation des tâches, double validation
  entreprise, historique des transitions et journal d'audit.
- **Résultats et reporting** : suivi des remboursements, résultats observés,
  rapport d'équité, indicateurs avec formule, période et population.
- **Gouvernance** : référentiel de règles versionné, dérogations plafonnées,
  notifications internes.
- **Interface React** responsive (ordinateur, tablette, mobile).

## Stack technique

- **Backend** : FastAPI (Python 3.11), SQLAlchemy, PostgreSQL, Alembic.
- **Frontend** : React 19, TypeScript, Vite, Tailwind CSS v4, Recharts.
- **Sécurité** : sessions serveur en cookie HttpOnly, MFA TOTP, verrouillage
  anti-force brute, permissions par rôle, isolation des schémas PostgreSQL.
- **Qualité** : 324 tests backend (pytest), lint ruff et oxlint, CI GitHub
  (tests PostgreSQL, build frontend, audit des dépendances, gitleaks, Docker).

## Démarrage local

Prérequis : Python 3.11+, PostgreSQL, Node.js 22+.

### Backend

```bash
cd backend
python -m venv venv
venv/Scripts/activate          # Windows
pip install -r requirements.txt
cp .env.example .env            # renseigner DATABASE_URL et JWT_SECRET_KEY
python -m alembic upgrade head
python scripts/apply_seed.py    # charger le référentiel
uvicorn app.main:app --reload
```

### Frontend

```bash
cd frontend
cp .env.example .env            # VITE_API_BASE_URL=http://localhost:8000
npm install
npm run dev
```

Ouvrir <http://localhost:5174>, puis cliquer sur « Accès rapide à la démo ».

### Démarrage en une commande (Windows)

Après avoir installé les dépendances (venv backend et `npm install` frontend) :

```bat
start-dev.cmd
```

Le script lance le backend sur le port 8000, le frontend sur le port 5174 et
ouvre <http://localhost:5174>. Utiliser `localhost` (et non `127.0.0.1`) pour
que le cookie de session de démonstration soit bien envoyé.

### Docker (optionnel)

```bash
cp deploy/dev.env.example deploy/dev.env   # renseigner POSTGRES_PASSWORD et JWT_SECRET_KEY
docker compose --env-file deploy/dev.env up --build
```

## Tests

```bash
cd backend
./venv/Scripts/python.exe -m pytest -q
```

Les tests utilisent le schéma PostgreSQL isolé `creditrisk_test`, jamais les
données de développement.

## Architecture du projet

```
backend/     API FastAPI, modèles, services métier, migrations Alembic, tests
frontend/    Interface React / TypeScript / Vite
deploy/      Exemples de configuration d'environnement et certificats de dev
documentation/  Cadrage, conception, développement, audit, captures, mode démo
scripts/     Archive livrable propre, sauvegarde, restauration, tests de charge
.github/     Workflow CI
```

Repères de base : 77 tables, 16 migrations Alembic (tête :
`0016_drop_legacy_role_check`).

## Sécurité et données

- Aucun secret n'est suivi dans le dépôt : les `.env` locaux sont ignorés.
  La CI exécute gitleaks sur l'historique complet.
- Les mots de passe sont hachés, jamais stockés en clair.
- La documentation OpenAPI reste désactivée par défaut et jamais en production.
- La démo ne copie aucune table nominative : seules les tables de référence
  (règles, types de prêt, barèmes) sont recopiées dans le schéma isolé.
- Les emails et exports réels sont désactivés en contexte de démonstration.

## Mise en ligne

Guide complet : [`documentation/deploiement.md`](documentation/deploiement.md)
(Docker, PostgreSQL, HTTPS, migrations, sauvegarde, mise à jour).

## Documentation

- `documentation/mode_demo.md` — fonctionnement et sécurité des modes de démo.
- `documentation/phase1_cadrage/README.md` — livrables de la phase 1.
- `documentation/phase2_conception/README.md` — livrables de la phase 2.
- `documentation/phase3_developpement/README.md` — environnements et conventions.
- `documentation/lot6_dossier_documentaire_et_recette.md` — recette et limites.
- `backend/README.md` — exploitation du backend.

## Lots livrés

- **2B** — éligibilité des personnes physiques : âge, domiciliation du salaire,
  ancienneté, CDD, titre de séjour, incidents, engagements, plage produit.
- **2C** — versionnement persistant des règles, dérogations plafonnées à 10
  points de DTI, code de refus obligatoire (R01–R14).
- **2D** — dépôt de pièces contrôlé (PDF/JPEG/PNG, 5 Mo), pièces expirées ou
  rejetées bloquées, KYC bloquant, participants.
- **4B** — résultats observés, concordance analyste/outil, rapport d'équité,
  rejeu du jeu de recette.
- **6** — documentation réécrite à partir du code et des tests.
- **Démo** — un mode de démonstration isolé et sécurisé.

## Limites connues

- Le bureau de crédit est simulé (aucun accès BCEAO/Creditinfo réel).
- Les modèles PD/LGD/EAD restent des sorties de règles non calibrées ; elles ne
  sont pas présentées comme des probabilités bancaires.
- Le rejeu du jeu de recette contrôle la cohérence des attendus et la version du
  référentiel ; il ne reconstitue pas un dossier complet pour chaque entrée.

- La démo utilise un seul rôle (`analyst`) et n'offre pas de suppression de
  clients ou de dossiers (l'application n'expose aucune route de suppression).
- La démo a besoin du privilège PostgreSQL `CREATE` sur la base ; il peut être
  retiré en production si la démo est désactivée (`DEMO_MODE_ENABLED=false`).

## Licence

[MIT](LICENSE) — Johan Nicky.
