from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models, payroll_engine, schemas
from app.auth import get_current_user
from app.database import get_db
from app.deps import get_current_rate_book, get_pay_matrix

router = APIRouter(prefix="/api/employees", tags=["employees"], dependencies=[Depends(get_current_user)])


def _with_group(employee: models.Employee) -> dict:
    """`group` isn't a stored column — it's derived from level, same as the FE's groupOf()."""
    return {
        "id": employee.id, "name": employee.name, "designation": employee.designation,
        "level": employee.level, "matrix_index": employee.matrix_index,
        "dob": employee.dob, "doj": employee.doj, "dor": employee.dor,
        "increment_month": employee.increment_month, "pan": employee.pan, "aadhaar": employee.aadhaar,
        "pension_scheme": employee.pension_scheme, "pran_or_gpf_no": employee.pran_or_gpf_no,
        "bank_account_no": employee.bank_account_no, "ifsc": employee.ifsc,
        "city_class": employee.city_class, "divyang": employee.divyang, "tax_regime": employee.tax_regime,
        "gpf_subscription": employee.gpf_subscription, "mobile": employee.mobile, "email": employee.email,
        "status": employee.status, "group": payroll_engine.group_of(employee.level),
    }


@router.get("", response_model=list[schemas.EmployeeSchema])
def list_employees(q: str | None = None, db: Session = Depends(get_db)):
    employees = db.scalars(select(models.Employee)).all()
    if q:
        needle = q.lower()
        employees = [
            e for e in employees
            if needle in e.name.lower() or needle in e.id.lower() or needle in e.designation.lower()
        ]
    return [_with_group(e) for e in employees]


@router.post("", response_model=schemas.EmployeeSchema, status_code=201)
def create_employee(payload: schemas.EmployeeCreate, db: Session = Depends(get_db)):
    if db.get(models.Employee, payload.id):
        raise HTTPException(status_code=409, detail=f"Employee {payload.id} already exists")
    employee = models.Employee(**payload.model_dump())
    db.add(employee)
    db.commit()
    db.refresh(employee)
    return _with_group(employee)


@router.get("/{employee_id}", response_model=schemas.EmployeeSchema)
def get_employee(employee_id: str, db: Session = Depends(get_db)):
    employee = db.get(models.Employee, employee_id)
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")
    return _with_group(employee)


@router.put("/{employee_id}", response_model=schemas.EmployeeSchema)
def update_employee(employee_id: str, payload: schemas.EmployeeUpdate, db: Session = Depends(get_db)):
    employee = db.get(models.Employee, employee_id)
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(employee, field, value)
    db.commit()
    db.refresh(employee)
    return _with_group(employee)


@router.delete("/{employee_id}", status_code=204)
def delete_employee(employee_id: str, db: Session = Depends(get_db)):
    employee = db.get(models.Employee, employee_id)
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")
    db.delete(employee)
    db.commit()


@router.get("/{employee_id}/payslip")
def preview_payslip(
    employee_id: str,
    lwp_days: int = 0,
    db: Session = Depends(get_db),
    rates: models.RateBook = Depends(get_current_rate_book),
    matrix: dict = Depends(get_pay_matrix),
):
    """A live preview computed from the current rate book — not persisted.
    Actual monthly payslips are generated and stored via a payroll run
    (POST /api/payroll-runs/{id}/compute)."""
    employee = db.get(models.Employee, employee_id)
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")
    advance_total = sum(a.emi for a in employee.advances)
    return payroll_engine.compute_pay(employee, rates, matrix, lwp_days, advance_total)
