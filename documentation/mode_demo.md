# Modes de démonstration

Deux modes permettent à un visiteur de découvrir CreditRisk AI sans aucun
identifiant, sans email et sans mot de passe. Ils sont indépendants de
l'authentification classique et isolés des données réelles.

| Mode | Bouton | Appel API | Badge |
| --- | --- | --- | --- |
| Compte de démonstration | **Accès rapide à la démo** | `POST /demo/session?mode=account` | `COMPTE DÉMO` |
| Démo libre | **Tester sans compte** | `POST /demo/session?mode=guest` | `MODE DÉMO LIBRE` |

Chaque mode crée sa propre session et son propre schéma isolé. Le mode est
stocké dans le registre (`demo_sessions.mode`), vérifié côté serveur et exposé
par `/auth/me` (`is_demo`, `demo_mode`) et `/demo/session`. Le défaut de
`POST /demo/session` est `guest`.

## Principe

1. Sur la page de connexion, les boutons **Accès rapide à la démo** et
   **Tester sans compte** appellent `POST /demo/session` avec le mode choisi
   (aucun identifiant n'est stocké ni transmis par le navigateur).
2. L'API crée un schéma PostgreSQL dédié `creditrisk_demo_<32 hex>` et y charge
   des données fictives (6 clients, 6 dossiers, 10 types de prêt, règles de
   référence). Seules les tables de référence sont recopiées depuis `public` ;
   aucune table nominative, aucun compte et aucune session réelle ne le sont.
3. L'API pose un cookie `creditrisk_demo_session` (HttpOnly, SameSite=Strict).
   Sa valeur est un jeton aléatoire opaque. Le registre
   `creditrisk_demo.demo_sessions` n'en stocke que l'empreinte SHA-256.
4. À chaque requête, le middleware résout le cookie côté serveur et attache la
   requête au schéma du visiteur. La connexion SQLAlchemy utilise
   `search_path = <schéma de démo>` uniquement : aucun repli vers `public`.
5. Le compte fictif a le rôle `analyst`. Il peut consulter les tableaux de bord,
   créer et modifier clients et dossiers, changer un statut autorisé, lire les
   rapports et les notifications. Les deux modes partagent ce compte dédié
   (`visiteur.demo@demo.invalid`), créé par `app/demo/seed.py` dans chaque
   schéma isolé.
6. L'interface affiche un badge et un message distincts selon le mode
   (`Compte démo` / `Mode démo libre`) et un bouton **Quitter la démonstration**.

## Restrictions appliquées côté serveur

| Action | Contrôle |
| --- | --- |
| Comptes, rôles, sessions réelles | `403` via `deny_in_demo` et `require_admin` |
| Mot de passe, profil, révocation de session | `403` via `deny_in_demo` |
| Dépôt et téléchargement de pièces | `403` via `deny_in_demo` (aucune écriture disque) |
| Assistant IA | `403` via `deny_in_demo` |
| Décision de crédit, double validation | Rôle `analyst` refusé par les règles existantes |
| Emails réels | `notifications_configured()` renvoie `False` en contexte démo |
| Export du journal d'audit | Désactivé en contexte démo (journal local au schéma) |
| Cookie forgé ou expiré | `401`, aucun accès |

## Cycle de vie

- **Inactivité** : 30 minutes (`DEMO_SESSION_INACTIVITY_MINUTES`).
- **Durée absolue** : 120 minutes (`DEMO_SESSION_ABSOLUTE_MINUTES`).
- **Quitter la démonstration** : `DELETE /demo/session` révoque la session et
  supprime le schéma.
- **Réinitialiser la démo** : `POST /demo/reset` reconstruit le schéma avec les
  données fictives d'origine.
- **Purge** : les sessions expirées sont supprimées au démarrage, à la création
  d'une nouvelle session et à la première requête qui utilise un cookie expiré.
- **Quotas** : 20 sessions actives au total, 3 par visiteur, 10 créations par
  minute et par visiteur.

## Maintenance et réinitialisation

Depuis `backend/` :

```bash
venv/Scripts/python.exe scripts/demo_maintenance.py status     # sessions actives
venv/Scripts/python.exe scripts/demo_maintenance.py purge      # supprime les expirées
venv/Scripts/python.exe scripts/demo_maintenance.py purge-all  # réinitialise toutes les démos
```

Un visiteur réinitialise sa propre session avec **Réinitialiser la démo**
(`POST /demo/reset`), qui reconstruit son schéma avec les données fictives
d'origine.

## Configuration

Voir la section « Mode démonstration sans authentification » dans
`backend/.env.example`. Pour désactiver le mode démo :
`DEMO_MODE_ENABLED=false`.

Aucune migration Alembic n'est nécessaire : le registre et le schéma de démo
sont créés par l'application avec le privilège `CREATE` sur la base. En
production, ce privilège peut être retiré après provisionnement ; le mode démo
doit alors être désactivé ou le compte doit garder `CREATE` sur la base.

## Limites connues

- Le compte de démo est un chargé de clientèle (`analyst`) : les validations
  superviseur, comité et la double validation entreprise ne sont pas jouables.
- L'assistant IA et le dépôt de pièces sont volontairement indisponibles.
- La création d'une session prend quelques secondes (création du schéma et
  chargement des données fictives).
- Les sessions actives sont limitées par le nombre de schémas simultanés ; un
  visiteur qui ferme son onglet sans quitter la démo libère sa place après
  expiration de l'inactivité.
- Derrière un reverse proxy, activer la prise en compte des en-têtes de proxy
  (par exemple `uvicorn --proxy-headers` avec des proxies de confiance) pour
  que le quota par visiteur utilise la vraie adresse client ; sinon tous les
  visiteurs partagent le quota de l'adresse du proxy.
