#!/usr/bin/env python3
"""LOT 5 — test de charge simple sur les listes paginées.

Outil : ce script (httpx asynchrone, une session authentifiée réelle), sans
dépendance supplémentaire. Scénario : N clients concurrents qui enchaînent des
lectures de listes paginées et du tableau de bord, sans réflexion entre deux
appels — c'est un plafond de débit, pas une simulation de trafic bancaire.

    cd backend
    venv/Scripts/python.exe ../scripts/load_test.py \
        --base-url http://127.0.0.1:8000 \
        --email charge.lot5@test.local --password 'MotDePasse!2026' \
        --concurrency 20 --duration 30

Les chiffres ne valent que pour la machine, la base et le jeu de données
utilisés. Ils ne s'extrapolent ni à une charge de production ni à une charge
bancaire réelle.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import statistics
import sys
import time

import httpx

DEFAULT_ENDPOINTS = (
    "/loans?page=1&page_size=50",
    "/loans?page=10&page_size=50",
    "/customers?page=1&page_size=50",
    "/dashboard/stats",
)


def login(base_url: str, email: str, password: str, cookie_name: str, timeout: float) -> str:
    with httpx.Client(base_url=base_url, timeout=timeout) as client:
        response = client.post(
            "/auth/login", data={"username": email, "password": password}
        )
        if response.status_code != 200:
            sys.exit(
                f"Connexion refusée (HTTP {response.status_code}). "
                "Vérifier le compte et le mot de passe."
            )
        token = client.cookies.get(cookie_name)
        if not token:
            sys.exit(f"Aucun cookie « {cookie_name} » renvoyé par /auth/login.")
        return token


def percentile(values: list[float], fraction: float) -> float:
    """Centile par rang le plus proche (aucune interpolation)."""
    if not values:
        return 0.0
    ordered = sorted(values)
    index = min(len(ordered) - 1, max(0, int(round(fraction * len(ordered))) - 1))
    return ordered[index]


def _row(label: str, samples: list[float], errors: int, elapsed: float) -> dict:
    return {
        "endpoint": label,
        "requetes": len(samples),
        "erreurs": errors,
        "debit_req_s": round(len(samples) / elapsed, 1) if elapsed else 0.0,
        "p50_ms": round(percentile(samples, 0.50), 1),
        "p95_ms": round(percentile(samples, 0.95), 1),
        "p99_ms": round(percentile(samples, 0.99), 1),
        "max_ms": round(max(samples), 1) if samples else 0.0,
        "moyenne_ms": round(statistics.fmean(samples), 1) if samples else 0.0,
    }


async def run(args, token: str) -> dict:
    headers = {"Authorization": f"Bearer {token}"}
    limits = httpx.Limits(
        max_connections=args.concurrency + 4,
        max_keepalive_connections=args.concurrency + 4,
    )
    samples: dict[str, list[float]] = {endpoint: [] for endpoint in args.endpoints}
    erreurs: dict[str, int] = {endpoint: 0 for endpoint in args.endpoints}
    motifs: dict[str, int] = {}

    async with httpx.AsyncClient(
        base_url=args.base_url, headers=headers, timeout=args.timeout, limits=limits
    ) as client:
        for endpoint in args.endpoints:
            response = await client.get(endpoint)
            if response.status_code != 200:
                sys.exit(f"Pré-chauffage impossible : {endpoint} → HTTP {response.status_code}")

        started = time.perf_counter()
        deadline = started + args.duration

        async def worker(index: int) -> None:
            tour = 0
            while time.perf_counter() < deadline:
                endpoint = args.endpoints[(index + tour) % len(args.endpoints)]
                tour += 1
                begun = time.perf_counter()
                try:
                    response = await client.get(endpoint)
                    elapsed_ms = (time.perf_counter() - begun) * 1000
                    if response.status_code == 200:
                        samples[endpoint].append(elapsed_ms)
                    else:
                        erreurs[endpoint] += 1
                        motifs[f"HTTP {response.status_code}"] = motifs.get(f"HTTP {response.status_code}", 0) + 1
                except Exception as exc:  # délai, connexion, protocole
                    erreurs[endpoint] += 1
                    nom = type(exc).__name__
                    motifs[nom] = motifs.get(nom, 0) + 1

        await asyncio.gather(*(worker(i) for i in range(args.concurrency)))
        elapsed = time.perf_counter() - started

    lignes = [
        _row(endpoint, samples[endpoint], erreurs[endpoint], elapsed)
        for endpoint in args.endpoints
    ]
    toutes = [value for values in samples.values() for value in values]
    total_ok = len(toutes)
    total_erreurs = sum(erreurs.values())
    return {
        "outil": "scripts/load_test.py (httpx asynchrone)",
        "concurrence": args.concurrency,
        "duree_s": round(elapsed, 1),
        "requetes_reussies": total_ok,
        "erreurs": total_erreurs,
        "taux_erreur_pct": round(100 * total_erreurs / max(1, total_ok + total_erreurs), 2),
        "debit_global_req_s": round(total_ok / elapsed, 1) if elapsed else 0.0,
        "global": {
            "p50_ms": round(percentile(toutes, 0.50), 1),
            "p95_ms": round(percentile(toutes, 0.95), 1),
            "p99_ms": round(percentile(toutes, 0.99), 1),
            "max_ms": round(max(toutes), 1) if toutes else 0.0,
        },
        "par_endpoint": lignes,
        "motifs_erreur": motifs,
    }


def afficher(rapport: dict) -> None:
    print(
        f"\n{rapport['outil']} — {rapport['concurrence']} clients, "
        f"{rapport['duree_s']} s"
    )
    print(f"{'requêtes':>12} {'erreurs':>8} {'req/s':>8} {'p50':>8} {'p95':>8} {'p99':>8} {'max':>8}  endpoint")
    for ligne in rapport["par_endpoint"]:
        print(
            f"{ligne['requetes']:>12} {ligne['erreurs']:>8} {ligne['debit_req_s']:>8} "
            f"{ligne['p50_ms']:>8} {ligne['p95_ms']:>8} {ligne['p99_ms']:>8} "
            f"{ligne['max_ms']:>8}  {ligne['endpoint']}"
        )
    global_ = rapport["global"]
    print(
        f"\nTotal : {rapport['requetes_reussies']} requêtes réussies, "
        f"{rapport['erreurs']} erreurs ({rapport['taux_erreur_pct']} %), "
        f"{rapport['debit_global_req_s']} req/s — "
        f"p50 {global_['p50_ms']} ms, p95 {global_['p95_ms']} ms, "
        f"p99 {global_['p99_ms']} ms, max {global_['max_ms']} ms"
    )
    if rapport["motifs_erreur"]:
        print(f"Motifs : {rapport['motifs_erreur']}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Test de charge LOT 5")
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--email", required=True)
    parser.add_argument("--password", required=True)
    parser.add_argument("--cookie-name", default="creditrisk_session")
    parser.add_argument("--concurrency", type=int, default=20)
    parser.add_argument("--duration", type=float, default=30.0)
    parser.add_argument("--timeout", type=float, default=30.0)
    parser.add_argument(
        "--endpoints",
        default=",".join(DEFAULT_ENDPOINTS),
        help="Liste d'URL séparées par des virgules",
    )
    parser.add_argument("--json-out", default="")
    parser.add_argument(
        "--max-error-rate",
        type=float,
        default=0.01,
        help="Taux d'erreur toléré (0.01 = 1 %%) avant code de sortie 1",
    )
    args = parser.parse_args()
    args.base_url = args.base_url.rstrip("/")
    args.endpoints = [item.strip() for item in args.endpoints.split(",") if item.strip()]

    token = login(args.base_url, args.email, args.password, args.cookie_name, args.timeout)
    rapport = asyncio.run(run(args, token))
    afficher(rapport)

    if args.json_out:
        with open(args.json_out, "w", encoding="utf-8") as handle:
            json.dump(rapport, handle, ensure_ascii=False, indent=2)
        print(f"Rapport JSON : {args.json_out}")

    if rapport["taux_erreur_pct"] / 100 > args.max_error_rate:
        sys.exit(1)


if __name__ == "__main__":
    main()
