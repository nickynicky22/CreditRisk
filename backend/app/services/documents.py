"""LOT 2D — pièces obligatoires du dossier.

Seules les pièces indispensables à tout dossier de particulier sont listées ici.
Les justificatifs liés à l'emploi ou au produit (bulletin de salaire, relevé
bancaire, contrat de travail, avis d'imposition, photo, autre) restent
facultatifs : une pièce facultative expirée ou rejetée ne doit pas bloquer
l'analyse de tout le dossier.
"""
from __future__ import annotations

MANDATORY_DOCUMENT_TYPES = frozenset({
    # Identité
    "cni",
    "passeport",
    "titre_sejour",
    "carte_consulaire",
    "attestation_identite",
    # Domicile
    "justificatif_domicile",
})
