import datetime as dt

from fastapi import Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models
from app.database import get_db


def get_current_rate_book(db: Session = Depends(get_db)) -> models.RateBook:
    """Most recent rate book whose effective_from has arrived."""
    today = dt.date.today()
    stmt = (
        select(models.RateBook)
        .where(models.RateBook.effective_from <= today)
        .order_by(models.RateBook.effective_from.desc(), models.RateBook.id.desc())
        .limit(1)
    )
    rates = db.scalars(stmt).first()
    if rates is None:
        raise HTTPException(status_code=500, detail="No rate book effective yet — run scripts/seed.py")
    return rates


def get_pay_matrix(db: Session = Depends(get_db)) -> dict[int, list[int]]:
    from app.payroll_engine import build_pay_matrix

    levels = db.scalars(select(models.PayLevelEntry)).all()
    if not levels:
        raise HTTPException(status_code=500, detail="Pay levels not seeded — run scripts/seed.py")
    return build_pay_matrix({lvl.level: lvl.entry_pay for lvl in levels})
