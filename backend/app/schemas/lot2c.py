"""Schémas Pydantic du Lot 2C."""
from datetime import date
from decimal import Decimal
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


class RuleVersionCreateIn(BaseModel):
    """Création d'une version de règle (endpoint `/lot2c/versions`)."""
    rule_code: str = Field(min_length=2, max_length=50)
    new_version: str = Field(min_length=1, max_length=20)
    # Si absent, le seuil de la règle opérationnelle existante est repris.
    threshold_value: Optional[str] = Field(default=None, max_length=100)
    effect_date: date
    label: Optional[str] = None
    comparison_operator: str = "<="
    is_blocking: bool = True
    payload: Optional[dict] = None


class VersionCreate(RuleVersionCreateIn):
    """Contrat historique `/lot2c/version` (auteur/approbateur déclarés)."""
    author: Optional[str] = None
    approver: Optional[str] = None


class VersionOut(BaseModel):
    """Sortie de création de version historique."""
    rule_code: str
    new_version: str
    parent_version: Optional[str] = None
    effect_date: str
    author: str
    approver: Optional[str]
    created_at: Optional[str]
    is_editable: bool
    modification_history: list


class RuleVersionApproveIn(BaseModel):
    decision_reason: Optional[str] = None


class DerogationCreateIn(BaseModel):
    loan_application_id: UUID
    rule_code: str = Field(min_length=2, max_length=50)
    reason: str = Field(min_length=20, max_length=4000)
    dti_after_percent: Decimal = Field(ge=0, le=100)


class DerogationApproveIn(BaseModel):
    decision_reason: Optional[str] = None


class RefusCodeCheck(BaseModel):
    code: str


class RefusCodeOut(BaseModel):
    code: str
    motif: str
    valid: bool


class DelegationCheck(BaseModel):
    amount_fcfa: Decimal
    user_role: str


class DelegationOut(BaseModel):
    allowed: bool
    reason: Optional[str] = None
    delegation_role: Optional[str] = None
    user_role: str
