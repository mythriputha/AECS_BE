from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import models, payroll_engine
from app.database import get_db
from app.deps import get_pay_matrix, get_rate_book

router = APIRouter(prefix="/api/tax", tags=["tax"])


@router.get("/{employee_id}")
def tax_projection(
    employee_id: str,
    db: Session = Depends(get_db),
    rates: models.RateBook = Depends(get_rate_book),
    matrix: dict = Depends(get_pay_matrix),
):
    employee = db.get(models.Employee, employee_id)
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")

    payslip = payroll_engine.compute_pay(employee, rates, matrix)
    other_regime = "old" if employee.regime == "new" else "new"
    alt = payroll_engine.compute_tax(
        payslip.annual_gross,
        other_regime,
        150_000 if other_regime == "old" else 0,
        payslip.hra * 12 * 0.6 if other_regime == "old" else 0,
    )
    return {
        "employee_id": employee_id,
        "regime": employee.regime,
        "current": payslip.tax,
        "other_regime": other_regime,
        "other_regime_total": alt.total,
        "slabs": [
            {"ceiling": None if s[0] == float("inf") else s[0], "rate": s[1]}
            for s in payroll_engine.TAX_RULES[employee.regime]["slabs"]
        ],
    }
