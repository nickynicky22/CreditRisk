# Mise en ligne (production)

Ce guide décrit le déploiement de CreditRisk AI sur un serveur Linux avec
Docker. La pile de production contient trois services : PostgreSQL, l'API
FastAPI et un proxy nginx (HTTPS + fichiers statiques React).

## Prérequis

- Un serveur Linux (2 Go de RAM minimum) avec Docker et le plugin
  `docker compose`.
- Un nom de domaine pointé vers l'adresse du serveur (enregistrement DNS `A`).
- Les ports 80 et 443 ouverts.
- Le dépôt cloné sur le serveur :

```bash
git clone https://github.com/nickynicky22/creditrisk-ai.git
cd creditrisk-ai
```

## 1. Variables d'environnement

Créer `deploy/prod.env` (jamais versionné) à partir de l'exemple :

```bash
cp deploy/prod.env.example deploy/prod.env
```

Renseigner toutes les valeurs :

| Variable | Valeur |
| --- | --- |
| `POSTGRES_USER` | `creditrisk` |
| `POSTGRES_PASSWORD` | mot de passe fort, 16 caractères minimum (`openssl rand -hex 24`) |
| `POSTGRES_DB` | `creditrisk_ai` |
| `JWT_SECRET_KEY` | secret aléatoire, 32 caractères minimum (`openssl rand -hex 32`) |
| `SERVER_NAME` | nom de domaine public, par exemple `creditrisk.mondomaine.com` |
| `HTTP_PORT` / `HTTPS_PORT` | `80` et `443` |

Le démarrage en `APP_ENV=production` refuse un secret faible ou repris d'un
exemple. Ne jamais committer `deploy/prod.env`.

## 2. Certificats TLS

Le proxy lit `deploy/certs/fullchain.pem` et `deploy/certs/privkey.pem`. Ils
doivent être lisibles par l'utilisateur du conteneur nginx (UID 101).

Avec Let's Encrypt (certbot), une fois le nom de domaine pointé :

```bash
sudo apt install certbot
sudo certbot certonly --standalone -d creditrisk.mondomaine.com
mkdir -p deploy/certs
sudo cp /etc/letsencrypt/live/creditrisk.mondomaine.com/fullchain.pem deploy/certs/
sudo cp /etc/letsencrypt/live/creditrisk.mondomaine.com/privkey.pem deploy/certs/
sudo chown root:101 deploy/certs/*.pem
sudo chmod 640 deploy/certs/*.pem
```

Penser à recharger le proxy après chaque renouvellement
(`docker compose --env-file deploy/prod.env -f docker-compose.prod.yml restart proxy`).

## 3. Base de données et référentiel

Démarrer d'abord la base, puis appliquer les migrations et le référentiel :

```bash
docker compose --env-file deploy/prod.env -f docker-compose.prod.yml up -d db
docker compose --env-file deploy/prod.env -f docker-compose.prod.yml run --rm api \
  sh -c "python -m alembic upgrade head && python scripts/apply_seed.py"
```

## 4. Démarrage de la pile

```bash
docker compose --env-file deploy/prod.env -f docker-compose.prod.yml up -d --build
```

Vérifications :

```bash
curl -fsS https://creditrisk.mondomaine.com/healthz
curl -fsS https://creditrisk.mondomaine.com/api/health/ready
```

La page de connexion doit s'ouvrir sur `https://creditrisk.mondomaine.com`.
Cliquer sur « Accès rapide à la démo » pour vérifier que le mode démonstration
fonctionne en production.

## 5. Exploitation

- **Journaux** : `docker compose --env-file deploy/prod.env -f docker-compose.prod.yml logs -f api`
- **Sauvegarde** : `./scripts/backup.sh` (conteneur `db` du compose de production) ;
  planifier avec cron, puis `./scripts/restore.sh` pour restaurer.
- **Mise à jour** :

```bash
git pull
docker compose --env-file deploy/prod.env -f docker-compose.prod.yml run --rm api \
  python -m alembic upgrade head
docker compose --env-file deploy/prod.env -f docker-compose.prod.yml up -d --build
```

- **Démo** : activée par défaut (`DEMO_MODE_ENABLED=true`). Pour la désactiver,
  ajouter `DEMO_MODE_ENABLED=false` à `deploy/prod.env` puis recréer l'API. La
  démo a besoin du privilège `CREATE` sur la base pour créer les schémas
  isolés ; l'utilisateur PostgreSQL propriétaire de la base le possède déjà.
  Nettoyage manuel : `docker compose ... exec -T api python scripts/demo_maintenance.py purge`.
- **Reverse proxy** : le compose sert déjà HTTPS. Si un autre proxy (Traefik,
  Caddy) termine TLS devant, adapter les ports et les certificats en
  conséquence.
- **En-têtes proxy** : pour un quota de démo correct par visiteur derrière un
  proxy, transmettre l'adresse réelle (`X-Forwarded-For`) et démarrer uvicorn
  avec `--proxy-headers` si le proxy n'est pas celui du compose.

## 6. Checklist de mise en ligne

1. Dépôt public à jour et CI verte sur `main`.
2. `deploy/prod.env` rempli avec des secrets uniques, hors du dépôt.
3. Certificat TLS valide pour `SERVER_NAME`.
4. Migrations à jour et référentiel chargé.
5. `/healthz` et `/api/health/ready` répondent.
6. Connexion classique refusée avec un mauvais mot de passe.
7. « Accès rapide à la démo » et « Tester sans compte » ouvrent une session
   avec les données fictives et le bon badge.
8. Sauvegarde planifiée et testée.
9. Lien public ajouté dans la fiche « Website » du dépôt GitHub et dans le
   portfolio.
