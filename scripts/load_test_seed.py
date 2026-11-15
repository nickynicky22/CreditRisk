#!/usr/bin/env python3
"""LOT 5 — jeu de données synthétique pour le test de charge.

Crée un compte de service (rôle ``credit_committee`` : vision globale, aucune
décision n'est prononcée) et N clients/dossiers **synthétiques**. Aucune donnée
réelle n'est lue ni copiée : à n'exécuter que sur une recette ou une copie.

    cd backend
    DATABASE_URL=... venv/Scripts/python.exe ../scripts/load_test_seed.py --customers 5000

Idempotent : les numéros de client sont déterministes (CR-CHARGE-000001…), et un
dossier n'est jamais créé deux fois pour le même client.
"""
from __future__ import annotations

import argparse
import pathlib
import sys

BACKEND_DIR = pathlib.Path(__file__).resolve().parents[1] / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from sqlalchemy import text  # noqa: E402

from app.auth.security import hash_password  # noqa: E402
from app.database import engine  # noqa: E402

CUSTOMER_PREFIX = "CR-CHARGE-"

INSERT_CUSTOMERS = """
INSERT INTO customers (
    id, customer_number, client_type, segment, customer_status,
    compliance_status, created_by, agency, created_at,
    first_name, last_name, phone_primary, email
)
SELECT gen_random_uuid(),
       :prefix || lpad(i::text, 6, '0'),
       'personne_physique',
       'particulier',
       'nouveau',
       'en_attente',
       :user_id,
       'AG-CHARGE',
       now() - (i || ' minutes')::interval,
       'Client',
       'Charge ' || i::text,
       '+2250700' || lpad(i::text, 6, '0'),
       'charge' || i::text || '@test.local'
FROM generate_series(1, :count) AS i
ON CONFLICT (customer_number) DO NOTHING
"""

# Les premiers passages du script laissaient ces colonnes vides ; la réponse
# /customers exige un téléphone. On complète les lignes existantes sans toucher
# à leur numéro ni à leur date de création.
COMPLETE_EXISTING = """
UPDATE customers
SET first_name = COALESCE(first_name, 'Client'),
    last_name = COALESCE(last_name, 'Charge'),
    phone_primary = COALESCE(phone_primary, '+2250700' || lpad(substr(customer_number, 11), 6, '0')),
    email = COALESCE(email, 'charge' || substr(customer_number, 11) || '@test.local')
WHERE customer_number LIKE :prefix_like
  AND (phone_primary IS NULL OR first_name IS NULL OR last_name IS NULL)
"""

INSERT_APPLICATIONS = """
INSERT INTO loan_applications (
    id, customer_id, loan_type_id, requested_amount_fcfa, currency,
    duration_months, proposed_rate_percent, fees_fcfa, insurance_fcfa,
    commission_fcfa, other_fees_fcfa, repayment_frequency, grace_period_months,
    personal_contribution_fcfa, loan_purpose, application_channel, status,
    usury_rate_checked, submitted_by, agency, submitted_at
)
SELECT gen_random_uuid(), c.id, 1, 2000000, 'XOF', 24, 12.0, 0, 0, 0, 0,
       'mensuelle', 0, 0, 'consommation_courante', 'agence', 'en_revue', TRUE,
       :user_id, 'AG-CHARGE', c.created_at + interval '1 minute'
FROM customers c
WHERE c.customer_number LIKE :prefix_like
  AND NOT EXISTS (
      SELECT 1 FROM loan_applications la WHERE la.customer_id = c.id
  )
LIMIT :count
"""


def ensure_service_account(conn, email: str, password: str) -> str:
    account_id = conn.execute(
        text("SELECT id FROM users WHERE email = :email"), {"email": email}
    ).scalar()
    password_hash = hash_password(password)
    if account_id is None:
        account_id = conn.execute(
            text(
                """
                INSERT INTO users (id, email, password_hash, full_name, role, is_active)
                VALUES (gen_random_uuid(), :email, :password_hash,
                        'Compte de charge LOT 5', 'credit_committee', TRUE)
                RETURNING id
                """
            ),
            {"email": email, "password_hash": password_hash},
        ).scalar()
    else:
        conn.execute(
            text("UPDATE users SET password_hash = :password_hash WHERE id = :id"),
            {"password_hash": password_hash, "id": account_id},
        )
    return str(account_id)


def main() -> None:
    parser = argparse.ArgumentParser(description="Jeu de données de charge (LOT 5)")
    parser.add_argument("--customers", type=int, default=5000)
    parser.add_argument("--applications", type=int, default=5000)
    parser.add_argument("--email", default="charge.lot5@test.local")
    parser.add_argument("--password", default="MotDePasse!2026")
    args = parser.parse_args()

    with engine.begin() as conn:
        user_id = ensure_service_account(conn, args.email, args.password)
        created_customers = conn.execute(
            text(INSERT_CUSTOMERS),
            {"prefix": CUSTOMER_PREFIX, "user_id": user_id, "count": args.customers},
        ).rowcount
        conn.execute(
            text(COMPLETE_EXISTING), {"prefix_like": f"{CUSTOMER_PREFIX}%"}
        )
        created_applications = conn.execute(
            text(INSERT_APPLICATIONS),
            {
                "user_id": user_id,
                "prefix_like": f"{CUSTOMER_PREFIX}%",
                "count": args.applications,
            },
        ).rowcount

        total_customers = conn.execute(
            text("SELECT count(*) FROM customers WHERE customer_number LIKE :p"),
            {"p": f"{CUSTOMER_PREFIX}%"},
        ).scalar()
        total_applications = conn.execute(
            text(
                """
                SELECT count(*) FROM loan_applications la
                JOIN customers c ON c.id = la.customer_id
                WHERE c.customer_number LIKE :p
                """
            ),
            {"p": f"{CUSTOMER_PREFIX}%"},
        ).scalar()

    print(f"Compte de service : {args.email} (id {user_id})")
    print(f"Clients créés : {created_customers} (total {total_customers})")
    print(f"Dossiers créés : {created_applications} (total {total_applications})")


if __name__ == "__main__":
    main()
