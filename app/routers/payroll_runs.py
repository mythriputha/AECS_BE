from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import get_db

router = APIRouter(prefix="/api/payroll-runs", tags=["payroll-runs"])

STAGES = ["leave_import", "computed", "exceptions_reviewed", "approved", "disbursed"]


@router.get("", response_model=list[schemas.PayrollRunSchema])
def list_runs(db: Session = Depends(get_db)):
    return db.scalars(select(models.PayrollRun).order_by(models.PayrollRun.period.desc())).all()


@router.post("", response_model=schemas.PayrollRunSchema, status_code=201)
def start_run(period: str, db: Session = Depends(get_db)):
    if db.scalar(select(models.PayrollRun).where(models.PayrollRun.period == period)):
        raise HTTPException(status_code=409, detail=f"Run for {period} already exists")
    run = models.PayrollRun(period=period, stage=STAGES[0])
    db.add(run)
    db.commit()
    db.refresh(run)
    return run


@router.put("/{run_id}/advance", response_model=schemas.PayrollRunSchema)
def advance_stage(run_id: int, db: Session = Depends(get_db)):
    run = db.get(models.PayrollRun, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Payroll run not found")
    idx = STAGES.index(run.stage)
    if idx == len(STAGES) - 1:
        raise HTTPException(status_code=400, detail="Run is already at its final stage")
    run.stage = STAGES[idx + 1]
    db.commit()
    db.refresh(run)
    return run
