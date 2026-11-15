from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from pydantic import BaseModel, ConfigDict

from app.database import get_db
from app.models import LoanType, User
from app.auth.dependencies import get_current_user

router = APIRouter(prefix="/loan-types", tags=["Types de prêt"])


class LoanTypeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    code: str
    label_fr: str
    segment: str
    min_rate_percent: float
    max_rate_percent: float
    max_duration_months: int


@router.get("", response_model=list[LoanTypeOut])
def list_loan_types(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return db.query(LoanType).order_by(LoanType.id).all()
