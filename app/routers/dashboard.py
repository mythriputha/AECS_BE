from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models, payroll_engine
from app.database import get_db
from app.deps import get_pay_matrix, get_rate_book

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/summary")
def summary(
    db: Session = Depends(get_db),
    rates: models.RateBook = Depends(get_rate_book),
    matrix: dict = Depends(get_pay_matrix),
):
    employees = db.scalars(select(models.Employee)).all()
    gross = ded = net = 0.0
    for e in employees:
        advance_total = sum(a.emi for a in e.advances)
        p = payroll_engine.compute_pay(e, rates, matrix, advance_total)
        gross += p.gross
        ded += p.total_deductions
        net += p.net

    by_group = {g: sum(1 for e in employees if e.group == g) for g in ("A", "B", "C", "D")}
    nps_count = sum(1 for e in employees if e.pension_scheme == "NPS")
    gpf_count = sum(1 for e in employees if e.pension_scheme == "GPF")
    contract_count = len(db.scalars(select(models.ContractTeacher)).all())

    return {
        "employees_on_roll": len(employees),
        "gross_pay": gross,
        "total_deductions": ded,
        "net_payable": net,
        "by_group": by_group,
        "nps_subscribers": nps_count,
        "gpf_subscribers": gpf_count,
        "contract_teachers": contract_count,
    }
