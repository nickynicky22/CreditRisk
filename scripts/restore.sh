#!/usr/bin/env bash
# LOT 5 — restauration d'un dump pg_dump -Fc.
#
#   RESTORE_CONFIRM=yes ./scripts/restore.sh backups/creditrisk_....dump
#
# La restauration REMPLACE les objets de la base cible (--clean --if-exists).
# Une sauvegarde de sécurité est fortement recommandée avant l'opération.
#
# Variables : DB_NAME, DB_USER, DB_CONTAINER, DB_COMPOSE_FILE, DB_SERVICE.
set -euo pipefail

DUMP_FILE="${1:-}"
if [ -z "$DUMP_FILE" ] || [ ! -f "$DUMP_FILE" ]; then
  echo "Usage : RESTORE_CONFIRM=yes $0 <fichier.dump>" >&2
  exit 2
fi

if [ "${RESTORE_CONFIRM:-no}" != "yes" ]; then
  echo "Restauration NON exécutée." >&2
  echo "Cette opération remplace les données de la base cible." >&2
  echo "Relancer avec RESTORE_CONFIRM=yes après avoir vérifié le dump et la cible." >&2
  exit 3
fi

DB_NAME="${DB_NAME:-creditrisk_ai}"
DB_USER="${DB_USER:-creditrisk}"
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

# Vérification de l'empreinte si elle accompagne le dump.
if [ -f "$DUMP_FILE.sha256" ]; then
  echo "Vérification de l'empreinte..."
  (cd "$(dirname "$DUMP_FILE")" && sha256sum -c "$(basename "$DUMP_FILE").sha256")
fi

# Vérification du sommaire avant toute écriture.
db_exec pg_restore --list < "$DUMP_FILE" > /dev/null

echo "Fermeture des connexions à $DB_NAME..."
db_exec psql -U "$DB_USER" -d postgres -v ON_ERROR_STOP=1 \
  -c "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = '$DB_NAME' AND pid <> pg_backend_pid();" \
  > /dev/null

echo "Restauration vers $DB_NAME..."
START=$(date +%s)
db_exec pg_restore -U "$DB_USER" -d "$DB_NAME" \
  --clean --if-exists --no-owner --no-privileges --single-transaction < "$DUMP_FILE"
END=$(date +%s)

echo "Restauration terminée en $((END - START)) s."
echo "Contrôle des effectifs :"
db_exec psql -U "$DB_USER" -d "$DB_NAME" -v ON_ERROR_STOP=1 -c "
  SELECT 'users' AS table_name, count(*) FROM users
  UNION ALL SELECT 'customers', count(*) FROM customers
  UNION ALL SELECT 'loan_applications', count(*) FROM loan_applications
  UNION ALL SELECT 'credit_decisions', count(*) FROM credit_decisions
  UNION ALL SELECT 'decision_rules', count(*) FROM decision_rules;
"

echo "Restauration réussie. Redémarrer l'API puis vérifier /health/ready."
