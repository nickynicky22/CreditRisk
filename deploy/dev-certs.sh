#!/usr/bin/env bash
# LOT 5 — certificat auto-signé pour les essais locaux du reverse proxy.
# La clé produite est LISIBLE PAR LE CONTENEUR non root (UID 101) : elle ne doit
# servir que sur un poste de développement. En production, monter les
# certificats de l'autorité de certification avec les droits restreints.
set -euo pipefail

CERT_DIR="${1:-deploy/certs}"
SERVER_NAME="${SERVER_NAME:-localhost}"

mkdir -p "$CERT_DIR"

if [ -f "$CERT_DIR/fullchain.pem" ] && [ -f "$CERT_DIR/privkey.pem" ]; then
  echo "Certificats déjà présents dans $CERT_DIR"
  exit 0
fi

# Git Bash (MSYS) réécrit les arguments qui ressemblent à des chemins :
# « -subj /CN=localhost » devenait un chemin Windows et openssl échouait en
# laissant seulement une clé privée orpheline. On désactive cette conversion.
rm -f "$CERT_DIR/fullchain.pem" "$CERT_DIR/privkey.pem"
MSYS_NO_PATHCONV=1 MSYS2_ARG_CONV_EXCL='*' openssl req -x509 -nodes -newkey rsa:2048 -days 365 \
  -keyout "$CERT_DIR/privkey.pem" \
  -out "$CERT_DIR/fullchain.pem" \
  -subj "/CN=${SERVER_NAME}" \
  -addext "subjectAltName=DNS:${SERVER_NAME},DNS:localhost,IP:127.0.0.1"

# Ne jamais laisser un demi-certificat derrière soi : le conteneur proxy
# refuserait de démarrer, sans que l'erreur désigne le script de génération.
for fichier in "$CERT_DIR/fullchain.pem" "$CERT_DIR/privkey.pem"; do
  if [ ! -s "$fichier" ]; then
    echo "ERREUR : $fichier absent ou vide après génération." >&2
    exit 1
  fi
done

chmod 644 "$CERT_DIR/fullchain.pem" "$CERT_DIR/privkey.pem"

echo "Certificat local généré dans $CERT_DIR (CN=${SERVER_NAME})."
echo "Attention : clé privée lisible par le conteneur, usage local uniquement."
