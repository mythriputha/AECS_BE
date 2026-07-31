import datetime as dt

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models, payroll_engine, schemas
from app.auth import get_current_user
from app.database import get_db
from app.deps import get_current_rate_book, get_pay_matrix

router = APIRouter(prefix="/api/payroll-runs", tags=["payroll-runs"], dependencies=[Depends(get_current_user)])

STAGES = ["leave_import", "computed", "exceptions_reviewed", "approved", "disbursed"]


@router.get("", response_model=list[schemas.PayrollRunSchema])
def list_runs(db: Session = Depends(get_db)):
    return db.scalars(select(models.PayrollRun).order_by(models.PayrollRun.period.desc())).all()


@router.post("", response_model=schemas.PayrollRunSchema, status_code=201)
def start_run(period: str, db: Session = Depends(get_db), rates: models.RateBook = Depends(get_current_rate_book)):
    if db.scalar(select(models.PayrollRun).where(models.PayrollRun.period == period)):
        raise HTTPException(status_code=409, detail=f"Run for {period} already exists")
    run = models.PayrollRun(period=period, status=STAGES[0], rate_book_id=rates.id)
    db.add(run)
    db.commit()
    db.refresh(run)
    return run


@router.put("/{run_id}/leave", response_model=list[schemas.PayrollRunLeaveSchema])
def set_leave(run_id: int, entries: list[schemas.PayrollRunLeaveEntry], db: Session = Depends(get_db)):
    run = db.get(models.PayrollRun, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Payroll run not found")

    for entry in entries:
        row = db.scalar(
            select(models.PayrollRunLeave).where(
                models.PayrollRunLeave.payroll_run_id == run_id,
                models.PayrollRunLeave.employee_id == entry.employee_id,
            )
        )
        if row:
            row.lwp_days = entry.lwp_days
        else:
            db.add(models.PayrollRunLeave(payroll_run_id=run_id, employee_id=entry.employee_id, lwp_days=entry.lwp_days))
    db.commit()
    return db.scalars(select(models.PayrollRunLeave).where(models.PayrollRunLeave.payroll_run_id == run_id)).all()


@router.post("/{run_id}/compute", response_model=list[schemas.PayslipSchema])
def compute_run(
    run_id: int,
    db: Session = Depends(get_db),
    matrix: dict = Depends(get_pay_matrix),
):
    run = db.get(models.PayrollRun, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Payroll run not found")
    rates = db.get(models.RateBook, run.rate_book_id)
    if not rates:
        raise HTTPException(status_code=500, detail="Payroll run has no rate book attached")

    leave_by_employee = {
        row.employee_id: row.lwp_days
        for row in db.scalars(select(models.PayrollRunLeave).where(models.PayrollRunLeave.payroll_run_id == run_id))
    }

    slips = []
    for employee in db.scalars(select(models.Employee)).all():
        advance_total = sum(a.emi for a in employee.advances)
        lwp_days = leave_by_employee.get(employee.id, 0)
        computed = payroll_engine.compute_pay(employee, rates, matrix, lwp_days, advance_total)

        existing = db.scalar(
            select(models.Payslip).where(
                models.Payslip.payroll_run_id == run_id, models.Payslip.employee_id == employee.id
            )
        )
        if existing:
            for field, value in computed.items():
                setattr(existing, field, value)
            slip = existing
        else:
            slip = models.Payslip(payroll_run_id=run_id, employee_id=employee.id, **computed)
            db.add(slip)
        slips.append(slip)

    run.status = "computed"
    db.commit()
    for slip in slips:
        db.refresh(slip)
    return slips


@router.get("/{run_id}/payslips", response_model=list[schemas.PayslipSchema])
def list_payslips(run_id: int, db: Session = Depends(get_db)):
    if not db.get(models.PayrollRun, run_id):
        raise HTTPException(status_code=404, detail="Payroll run not found")
    return db.scalars(select(models.Payslip).where(models.Payslip.payroll_run_id == run_id)).all()


@router.put("/{run_id}/advance", response_model=schemas.PayrollRunSchema)
def advance_stage(run_id: int, db: Session = Depends(get_db)):
    run = db.get(models.PayrollRun, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Payroll run not found")
    if run.status not in STAGES:
        raise HTTPException(status_code=400, detail=f"Unrecognized stage '{run.status}'")
    idx = STAGES.index(run.status)
    if idx == len(STAGES) - 1:
        raise HTTPException(status_code=400, detail="Run is already at its final stage")
    run.status = STAGES[idx + 1]
    if run.status == "approved":
        run.approved_at = dt.datetime.utcnow()
    db.commit()
    db.refresh(run)
    return run
