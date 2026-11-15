#!/usr/bin/env bash
# LOT 5 — sauvegarde PostgreSQL au format personnalisé (pg_dump -Fc).
#
# Deux modes :
#   * conteneur explicite : DB_CONTAINER=mon_conteneur ./scripts/backup.sh
#   * compose (défaut)    : ./scripts/backup.sh
#     utilise DB_COMPOSE_FILE (défaut docker-compose.prod.yml) et DB_SERVICE (db).
#
# Variables : DB_NAME, DB_USER, BACKUP_DIR (backups), RETENTION_DAYS (14).
# Le mot de passe n'est jamais demandé : pg_dump s'exécute DANS le conteneur,
# où l'authentification locale est déjà configurée.
set -euo pipefail

DB_NAME="${DB_NAME:-creditrisk_ai}"
DB_USER="${DB_USER:-creditrisk}"
BACKUP_DIR="${BACKUP_DIR:-backups}"
RETENTION_DAYS="${RETENTION_DAYS:-14}"
DB_CONTAINER="${DB_CONTAINER:-}"
DB_COMPOSE_FILE="${DB_COMPOSE_FILE:-docker-compose.prod.yml}"
DB_SERVICE="${DB_SERVICE:-db}"

db_exec() {
  if [ -n "$DB_CONTAINER" ]; then
    docker exec -i "$DB_CONTAINER" "$@"
  else
    docker compose -f "$DB_COMPOSE_FILE" exec -T "$DB_SERVICE" "$@"
  fi
}

mkdir -p "$BACKUP_DIR"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
TARGET="$BACKUP_DIR/creditrisk_${STAMP}.dump"

echo "Sauvegarde de la base $DB_NAME vers $TARGET"
START=$(date +%s)

# -Fc : format personnalisé, compressé, restaurable table par table.
db_exec pg_dump -U "$DB_USER" -d "$DB_NAME" -Fc > "$TARGET"

END=$(date +%s)
BYTES=$(wc -c < "$TARGET" | tr -d ' ')
if [ "$BYTES" -lt 1024 ]; then
  echo "ERREUR : sauvegarde suspicieusement petite ($BYTES octets)." >&2
  rm -f "$TARGET"
  exit 1
fi

# Vérification du sommaire : un dump tronqué échoue ici, pas au moment du sinistre.
db_exec pg_restore --list < "$TARGET" > /dev/null

# L'empreinte porte le NOM DU FICHIER SEUL, pas son chemin : restore.sh la
# revérifie depuis le dossier du dump, et un chemin relatif au dépôt n'y
# existerait pas.
if command -v sha256sum >/dev/null 2>&1;
  then CHECKSUM_TOOL="sha256sum"
  else CHECKSUM_TOOL="shasum -a 256"
fi
( cd "$(dirname "$TARGET")" && $CHECKSUM_TOOL "$(basename "$TARGET")" > "$(basename "$TARGET").sha256" )

echo "Terminé en $((END - START)) s — $BYTES octets"
echo "Empreinte : $(cut -d' ' -f1 "$TARGET.sha256")"

# Rétention : suppression des dumps plus anciens que RETENTION_DAYS jours.
if [ "$RETENTION_DAYS" -gt 0 ]; then
  find "$BACKUP_DIR" -name 'creditrisk_*.dump' -type f -mtime "+$RETENTION_DAYS" -print -delete
  find "$BACKUP_DIR" -name 'creditrisk_*.dump.sha256' -type f -mtime "+$RETENTION_DAYS" -print -delete
fi

echo "$TARGET"
