from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models, payroll_engine
from app.database import get_db
from app.deps import get_pay_matrix

router = APIRouter(prefix="/api/pay-matrix", tags=["pay-matrix"])


@router.get("")
def read_pay_matrix(matrix: dict = Depends(get_pay_matrix)):
    return {
        "cells": payroll_engine.CELLS,
        "levels": {
            str(level): {"amounts": amounts, "group": payroll_engine.group_of(level)}
            for level, amounts in sorted(matrix.items())
        },
    }


@router.get("/levels")
def list_pay_levels(db: Session = Depends(get_db)):
    return db.scalars(select(models.PayLevel).order_by(models.PayLevel.level)).all()


@router.put("/levels/{level}")
def update_pay_level(level: int, entry_pay: int, db: Session = Depends(get_db)):
    row = db.get(models.PayLevel, level)
    if row is None:
        row = models.PayLevel(level=level, entry_pay=entry_pay)
        db.add(row)
    else:
        row.entry_pay = entry_pay
    db.commit()
    return {"level": level, "entry_pay": entry_pay}
