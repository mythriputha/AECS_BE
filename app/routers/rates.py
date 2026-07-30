from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app import schemas
from app.database import get_db
from app.deps import get_rate_book

router = APIRouter(prefix="/api/rates", tags=["rates"])


@router.get("", response_model=schemas.RateBookSchema)
def read_rates(rates=Depends(get_rate_book)):
    return rates


@router.put("", response_model=schemas.RateBookSchema)
def update_rates(payload: schemas.RateBookUpdate, db: Session = Depends(get_db), rates=Depends(get_rate_book)):
    updates = payload.model_dump(exclude_unset=True)
    if "chss_slabs" in updates:
        updates["chss_slabs"] = [s if isinstance(s, dict) else s.model_dump() for s in updates["chss_slabs"]]
    for field, value in updates.items():
        setattr(rates, field, value)
    db.commit()
    db.refresh(rates)
    return rates
