from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models, schemas
from app.auth import get_current_user
from app.database import get_db
from app.deps import get_current_rate_book

router = APIRouter(prefix="/api/rates", tags=["rates"], dependencies=[Depends(get_current_user)])


@router.get("/current", response_model=schemas.RateBookSchema)
def read_current_rates(rates: models.RateBook = Depends(get_current_rate_book)):
    return rates


@router.get("", response_model=list[schemas.RateBookSchema])
def list_rate_books(db: Session = Depends(get_db)):
    return db.scalars(select(models.RateBook).order_by(models.RateBook.effective_from.desc())).all()


@router.post("", response_model=schemas.RateBookSchema, status_code=201)
def create_rate_book(payload: schemas.RateBookCreate, db: Session = Depends(get_db)):
    """Rates are versioned, not edited in place — historic bills keep the rates
    in force when they were passed. This adds a new version effective from a given date."""
    row = models.RateBook(
        effective_from=payload.effective_from,
        da_percent=payload.da_percent,
        hra=payload.hra.model_dump(),
        ta=payload.ta.model_dump(),
        chss=[s.model_dump() for s in payload.chss],
        gslis=payload.gslis.model_dump(),
        frs=payload.frs.model_dump(),
        nps_employee=payload.nps_employee,
        nps_employer=payload.nps_employer,
        professional_tax=payload.professional_tax,
        contract_tds=payload.contract_tds,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row
