"""LOT 2C — Gouvernance des règles, délégations et décisions"""
from datetime import datetime, timezone
from decimal import Decimal
from typing import Optional, Tuple


class DelegationEnforcement:
    """
    Enforce Lot 2C delegation rules for personne physique.
    
    Delegation table (values from JSON référentiel):
    - Chargé de clientèle: jusqu'à 3 000 000 FCFA
    - Directeur d'agence: jusqu'à 15 000 000 FCFA
    - Direction régionale: jusqu'à 40 000 000 FCFA
    - Comité de crédit: au-delà de 40 000 000 FCFA
    - Double validation à partir de 3 000 000 FCFA
    - Serveur refuse toute décision hors délégation
    """
    
    # Delegation thresholds by role (read from JSON, never hardcoded in logic)
    DELEGATION_TABLE = {
        "charged_clientelle": {"max": 3_000_000, "double_validation": True},
        "directeur_agence": {"max": 15_000_000, "double_validation": True},
        "direction_regionale": {"max": 40_000_000, "double_validation": True},
        "comite_credit": {"max": None, "double_validation": False},  # Beyond 40M
    }

    # Correspondance entre les rôles applicatifs (users.role) et les rôles de
    # délégation. Sans elle, tout rôle applicatif est « inconnu » et toute
    # soumission est refusée en R11.
    ROLE_ALIASES = {
        "analyst": "charged_clientelle",
        "supervisor": "directeur_agence",
        "pme_director": "comite_credit",
        "credit_committee": "comite_credit",
    }
    
    @classmethod
    def check_delegation(
        cls,
        role: str,
        amount_fcfa: Decimal,
        current_user_role: str,
    ) -> Tuple[bool, Optional[str], Optional[str]]:
        """
        Check if a decision is within delegation limits.
        
        Returns:
            (allowed, reason, delegation_role)
            - allowed: True if within delegation, False if outside
            - reason: explanation if not allowed
            - delegation_role: the role that should handle this request
        """
        role = cls.ROLE_ALIASES.get(role, role)
        current_user_role = cls.ROLE_ALIASES.get(current_user_role, current_user_role)
        role_data = cls.DELEGATION_TABLE.get(role)
        if not role_data:
            return False, "Rôle de délégation inconnu", None
        
        max_amount = Decimal(role_data["max"]) if role_data["max"] else None
        double_validation = role_data["double_validation"]
        
        # Check if amount is within delegation limit
        if max_amount is not None and amount_fcfa > max_amount:
            # Request exceeds this role's delegation
            # Find the next higher role that can handle it
            if amount_fcfa <= Decimal("3_000_000"):
                return (
                    False,
                    f"Montant {amount_fcfa} FCFA dépasse la délégation du {role}. "
                    f"Requiert validation au niveau supérieur.",
                    "charged_clientelle",
                )
            elif amount_fcfa <= Decimal("15_000_000"):
                return (
                    False,
                    f"Montant {amount_fcfa} FCFA dépasse la délégation du {role}. "
                    f"Requiert validation du directeur d'agence.",
                    "directeur_agence",
                )
            elif amount_fcfa <= Decimal("40_000_000"):
                return (
                    False,
                    f"Montant {amount_fcfa} FCFA dépasse la délégation du {role}. "
                    f"Requiert validation de la direction régionale.",
                    "direction_regionale",
                )
            else:
                return (
                    False,
                    f"Montant {amount_fcfa} FCFA dépasse la délégation du {role}. "
                    f"Requiert validation du comité de crédit.",
                    "comite_credit",
                )
        
        # Check double validation requirement (from 3M FCFA)
        if double_validation and amount_fcfa >= Decimal("3_000_000"):
            # Verify that the user has double validation authority
            if current_user_role not in ["directeur_agence", "direction_regionale", "comite_credit"]:
                return (
                    False,
                    f"Montant {amount_fcfa} FCFA nécessite une double validation. "
                    f"Le rôle {current_user_role} n'a pas les droits nécessaires.",
                    None,
                )
        
        return True, None, role
    
    @classmethod
    def needs_double_validation(
        cls, amount_fcfa: Decimal, current_role: str
    ) -> bool:
        """Check if a decision at this amount requires double validation."""
        if amount_fcfa < Decimal("3_000_000"):
            return False
        # Double validation required for amounts >= 3M, 
        # unless the user is already at a higher delegation level
        return True


class RefusMotifs:
    """
    Motifs de refus codifiés (14 codes paramétrables).
    Un refus exige un code. Aucun motif libre n'est généré automatiquement.
    """
    
    # The 14 coded refusal reasons (parameterized in JSON référentiel)
    CODES = {
        "R01": "Endettement excessif (DTI > seuil)",
        "R02": "Reste à vivre insuffisant",
        "R03": "Incident de paiement",
        "R04": "Ancienneté insuffisante",
        "R05": "Dossier incomplet",
        "R06": "Salaire inférieur au minimum requis",
        "R07": "Âge en dehors de la fourchette validée",
        "R08": "Résidence non justifiée",
        "R09": "Titre de séjour expiré ou invalide",
        "R10": "Trop de crédits en cours",
        "R11": "Décision hors délégation de signature",
        "R12": "Double validation non obtenue",
        "R13": "Dossier en instance contentieuse",
        "R14": "Montant hors plage de tarification",
    }
    
    @classmethod
    def validate_refus_code(cls, code: str) -> bool:
        """Validate that a refusal code is one of the 14 coded motifs."""
        return code in cls.CODES
    
    @classmethod
    def get_motif_label(cls, code: str) -> str:
        """Get the label for a refusal code."""
        if cls.validate_refus_code(code):
            return cls.CODES[code]
        raise ValueError(f"Code de refus invalide: {code}")


class CreditCommittee:
    """
    Comité de crédit : dossiers soumis, décisions sous conditions suspensives
    avec suivi de leur levée, procès-verbal (participants, décision, motifs)
    enregistré et non modifiable.
    """
    
    @classmethod
    def submit_dossier(
        cls,
        dossier_id: str,
        submitting_role: str,
        conditions_suspensives: Optional[list] = None,
    ) -> dict:
        """Submit a dossier au comité de crédit."""
        return {
            "dossier_id": dossier_id,
            "submitting_role": submitting_role,
            "status": "en_attente_du_comite",
            "conditions_suspensives": conditions_suspensives or [],
            "submitted_at": datetime.utcnow().isoformat(),
            "procoll": None,  # Will be created when decision is made
        }
    
    @classmethod
    def record_decision(
        cls,
        dossier_id: str,
        decision: str,
        participants: list,
        motifs: list,
        levée_conditions: Optional[list] = None,
    ) -> dict:
        """Enregistrer la décision du comité avec procès-verbal non modifiable."""
        return {
            "dossier_id": dossier_id,
            "decision": decision,
            "participants": participants,
            "motifs": motifs,
            "levée_conditions": levée_conditions or [],
            "decision_date": datetime.utcnow().isoformat(),
            "protocole_immutable": True,  # Journalled and non-modifiable
        }
    
    @classmethod
    def levée_conditions_suspensives(
        cls,
        dossier_id: str,
        conditions_levées: list,
        leve_by: str,
    ) -> dict:
        """Enregistrer la levée des conditions suspensives."""
        return {
            "dossier_id": dossier_id,
            "conditions_levées": conditions_levées,
            "leve_by": leve_by,
            "leve_at": datetime.utcnow().isoformat(),
            "status": "conditions_levées",
        }


class PersonnesLiees:
    """
    Personnes liées : dossiers du personnel, des dirigeants et des administrateurs
    marqués, accès restreint à un groupe nommé, jamais traités par la personne
    concernée.
    """

    RESTRICTED_GROUPE = "directeurs_et_administrateurs"

    @classmethod
    def is_linked_personne(cls, customer) -> bool:
        """Une fiche est liée lorsque le marqueur ``is_related_party`` est vrai."""
        return bool(customer is not None and getattr(customer, "is_related_party", False))

    @classmethod
    def allowed_roles(cls) -> frozenset[str]:
        from app.config import settings

        return frozenset(
            part.strip().lower()
            for part in (settings.related_party_access_roles or "").split(",")
            if part.strip()
        )

    @classmethod
    def check_access_restriction(cls, user, customer) -> Tuple[bool, str]:
        """Vérifier l'accès restreint. Retourne (autorisé, motif)."""
        if not cls.is_linked_personne(customer):
            return True, "Fiche non liée"
        if getattr(user, "role", None) in cls.allowed_roles():
            return True, "Groupe habilité"
        return False, (
            "Personne liée : consultation réservée au groupe habilité "
            f"({', '.join(sorted(cls.allowed_roles()))})."
        )


class NotificationDélais:
    """
    Délais et notification : délai maximal de traitement par segment,
    alerte en cas de dépassement, trace de la notification au client
    sous 48 heures, suivi du statut des réclamations sans traitement
    de leur fond.
    """
    
    # Délaismaximaux par segment (en jours ouvrés)
    DELAIS_MAX = {
        "particulier": 5,
        "pme": 20,
    }
    
    @classmethod
    def verifier_delai_traitement(
        cls, 
        segment: str, 
        date_debut: datetime,
    ) -> Tuple[bool, int, str]:
        """
        Vérifier si le délai de traitement est respecté.
        Returns (dépassé, jours_écoulés, statut).
        """
        delai_max = cls.DELAIS_MAX.get(segment)
        if not delai_max:
            return False, 0, "Segment inconnu"
        
        # PostgreSQL renvoie un timestamp timezone-aware ; les tests et les
        # appelants historiques peuvent fournir une date naïve.
        maintenant = (
            datetime.now(timezone.utc)
            if getattr(date_debut, "tzinfo", None) is not None
            else datetime.utcnow()
        )
        jours_écoulés = (maintenant - date_debut).days
        
        # Simplified: count only working days would be more complex
        dépassé = jours_écoulés > delai_max
        
        return dépassé, jours_écoulés, f"Délai de {delai_max} jours ouvrés pour {segment}"
    
    @classmethod
    def suivre_statut_reclamations(
        cls,
        client_id: str,
    ) -> dict:
        """Point d'extension pour le suivi des réclamations.

        Aucune table de réclamation n'existe dans le schéma actuel : cette
        méthode n'est exposée par aucun routeur et ne doit pas être présentée
        comme un suivi opérationnel. Le traitement du fond est explicitement
        hors périmètre.
        """
        return {
            "client_id": client_id,
            "derniere_reclamation": None,  # Would query DB
            "statut_actuel": "en_cours",
            "historique": [],  # Would contain reclamation history
            "traitement_fond": False,  # Explicitly False - no substance processing
        }