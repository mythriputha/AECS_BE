from fastapi import Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models
from app.database import get_db


def get_rate_book(db: Session = Depends(get_db)) -> models.RateBook:
    rates = db.get(models.RateBook, 1)
    if rates is None:
        raise HTTPException(status_code=500, detail="Rate book not seeded — run scripts/seed.py")
    return rates


def get_pay_matrix(db: Session = Depends(get_db)) -> dict[int, list[int]]:
    from app.payroll_engine import build_pay_matrix

    levels = db.scalars(select(models.PayLevel)).all()
    if not levels:
        raise HTTPException(status_code=500, detail="Pay levels not seeded — run scripts/seed.py")
    return build_pay_matrix({lvl.level: lvl.entry_pay for lvl in levels})
