from datetime import date
from decimal import Decimal
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict


class CollateralIn(BaseModel):
    collateral_type: str = Field(
        pattern="^(hypotheque|nantissement|nantissement_materiel|nantissement_fonds_commerce|gage_stocks|caution|caution_solidaire|garantie_personnelle|garantie_bancaire|assurance)$"
    )
    owner_type: Optional[str] = Field(default=None, pattern="^(proprietaire|co_proprietaire)$")
    declared_value_fcfa: Optional[Decimal] = Field(default=None, ge=0)
    appraised_value_fcfa: Optional[Decimal] = Field(default=None, ge=0)
    estimated_value_fcfa: Optional[Decimal] = Field(default=None, ge=0)
    valuation_date: Optional[date] = None
    retention_rate_percent: Optional[Decimal] = Field(default=None, ge=0, le=100)
    lien_rank: Optional[int] = Field(default=None, ge=1)
    liquidity_level: Optional[str] = Field(default=None, pattern="^(faible|moyen|eleve)$")
    location: Optional[str] = None


class CollateralOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    collateral_type: str
    declared_value_fcfa: Optional[Decimal] = None
    appraised_value_fcfa: Optional[Decimal] = None
    estimated_value_fcfa: Optional[Decimal] = None
    valuation_date: Optional[date] = None
    retention_rate_percent: Optional[Decimal] = None
    lien_rank: Optional[int] = None
    net_realizable_value_fcfa: Optional[Decimal] = None
    ltv_ratio: Optional[Decimal] = None
    coverage_ratio: Optional[Decimal] = None
