"""LOT 2E — registre des traitements.

Le registre décrit les traitements réellement présents dans l'application. Les
durées, destinataires et transferts sont des **hypothèses à valider par la
banque** ; aucune conformité n'est affirmée par ce document.
"""

TRAITEMENTS = (
    {
        "nom": "Instruction d'une demande de crédit",
        "finalite": "Évaluer la solvabilité, la capacité de remboursement et le risque de crédit.",
        "base_legale": "Exécution d'un contrat ou mesures précontractuelles (hypothèse à valider).",
        "donnees": (
            "Identité, coordonnées, situation familiale, emploi et revenus, "
            "charges et dettes, garanties, pièces justificatives, données du dossier."
        ),
        "duree": "Durée du prêt + 10 ans pour un dossier accordé ; 5 ans pour un refus (hypothèse à valider).",
        "destinataires": "Analystes, superviseurs, comité de crédit, conformité et audit interne.",
        "transferts": (
            "Aucun transfert par défaut ; voir le traitement d'explication IA "
            "pour le mode gemini, désactivé par défaut."
        ),
    },
    {
        "nom": "Gestion de la relation client",
        "finalite": "Tenir la fiche client, l'historique des dossiers et le suivi de la relation.",
        "base_legale": "Exécution du contrat et obligation légale de connaissance du client (hypothèse).",
        "donnees": "Identité, coordonnées, adresses, situation professionnelle, documents et échanges.",
        "duree": "Durée de la relation + durée de conservation légale (à valider).",
        "destinataires": "Agence, back-office, conformité.",
        "transferts": "Aucun transfert identifié dans le code.",
    },
    {
        "nom": "Lutte contre le blanchiment et le financement du terrorisme",
        "finalite": "Vérifier l'identité, les bénéficiaires effectifs et les personnes politiquement exposées.",
        "base_legale": "Obligation légale (hypothèse à valider avec la conformité).",
        "donnees": "Identité, pièces, RCCM/NIF, bénéficiaires effectifs, PPE, alertes.",
        "duree": "Durée de la relation + 5 ans (hypothèse à valider).",
        "destinataires": "Conformité, audit interne, autorité de supervision sur réquisition.",
        "transferts": "Aucun transfert identifié dans le code.",
    },
    {
        "nom": "Journal d'audit et sécurité",
        "finalite": "Tracer les accès et décisions, détecter les altérations et les incidents de sécurité.",
        "base_legale": "Intérêt légitime et obligations de sécurité (hypothèse).",
        "donnees": "Identifiant utilisateur, ressource, action, horodatage, valeurs avant/après.",
        "duree": "5 ans par défaut (paramètre AUDIT_RETENTION_YEARS, hypothèse).",
        "destinataires": "Audit interne, RSSI, supervision SIEM.",
        "transferts": "Export SIEM interne ; aucun transfert hors établissement identifié.",
    },
    {
        "nom": "Explication assistée par IA (hors décision)",
        "finalite": "Produire une explication en langage naturel de la recommandation, sans modifier la décision.",
        "base_legale": "Intérêt légitime (hypothèse), désactivé par défaut.",
        "donnees": (
            "Éléments du dossier strictement nécessaires à l'explication ; "
            "aucune donnée réelle en mode cloud."
        ),
        "duree": "Journal d'audit, 5 ans par défaut (hypothèse).",
        "destinataires": "Fournisseur local ou cloud selon AI_MODE.",
        "transferts": (
            "Aucun transfert en mode disabled ou local. En mode gemini, réservé "
            "aux données synthétiques, des éléments peuvent être transmis au "
            "fournisseur cloud ; ce mode est désactivé par défaut et interdit "
            "sur des données réelles."
        ),
    },
)


def build_processing_register() -> str:
    """Retourne le registre en Markdown, prêt à être relu et validé."""
    lines = [
        "# Registre des traitements — CreditRisk AI",
        "",
        "Document généré depuis le code de l'application. Les durées, bases légales,",
        "destinataires et transferts sont des **hypothèses à valider par la banque** ;",
        "ce registre ne constitue pas une déclaration de conformité.",
        "",
    ]
    for index, item in enumerate(TRAITEMENTS, start=1):
        lines.extend(
            [
                f"## {index}. {item['nom']}",
                "",
                f"**Finalité** : {item['finalite']}",
                "",
                f"**Base légale (hypothèse)** : {item['base_legale']}",
                "",
                f"**Catégories de données** : {item['donnees']}",
                "",
                f"**Durée de conservation (hypothèse)** : {item['duree']}",
                "",
                f"**Destinataires** : {item['destinataires']}",
                "",
                f"**Transferts** : {item['transferts']}",
                "",
            ]
        )
    lines.extend(
        [
            "## Points à valider",
            "",
            "- Durées de conservation et base légale de chaque traitement.",
            "- Destinataires réels et sous-traitants éventuels.",
            "- Transferts hors Côte d'Ivoire et garanties associées.",
            "- Procédure de réponse aux demandes d'accès et de rectification.",
            "",
        ]
    )
    return "\n".join(lines)
