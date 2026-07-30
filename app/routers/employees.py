from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models, payroll_engine, schemas
from app.database import get_db
from app.deps import get_pay_matrix, get_rate_book

router = APIRouter(prefix="/api/employees", tags=["employees"])


@router.get("", response_model=list[schemas.EmployeeSchema])
def list_employees(q: str | None = None, db: Session = Depends(get_db)):
    stmt = select(models.Employee)
    employees = db.scalars(stmt).all()
    if q:
        needle = q.lower()
        employees = [
            e for e in employees
            if needle in e.name.lower() or needle in e.id.lower() or needle in e.designation.lower()
        ]
    return employees


@router.post("", response_model=schemas.EmployeeSchema, status_code=201)
def create_employee(payload: schemas.EmployeeCreate, db: Session = Depends(get_db)):
    if db.get(models.Employee, payload.id):
        raise HTTPException(status_code=409, detail=f"Employee {payload.id} already exists")
    employee = models.Employee(**payload.model_dump())
    db.add(employee)
    db.commit()
    db.refresh(employee)
    return employee


@router.get("/{employee_id}", response_model=schemas.EmployeeSchema)
def get_employee(employee_id: str, db: Session = Depends(get_db)):
    employee = db.get(models.Employee, employee_id)
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")
    return employee


@router.put("/{employee_id}", response_model=schemas.EmployeeSchema)
def update_employee(employee_id: str, payload: schemas.EmployeeUpdate, db: Session = Depends(get_db)):
    employee = db.get(models.Employee, employee_id)
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(employee, field, value)
    db.commit()
    db.refresh(employee)
    return employee


@router.delete("/{employee_id}", status_code=204)
def delete_employee(employee_id: str, db: Session = Depends(get_db)):
    employee = db.get(models.Employee, employee_id)
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")
    db.delete(employee)
    db.commit()


@router.get("/{employee_id}/payslip", response_model=schemas.PayslipSchema)
def get_payslip(
    employee_id: str,
    db: Session = Depends(get_db),
    rates: models.RateBook = Depends(get_rate_book),
    matrix: dict = Depends(get_pay_matrix),
):
    employee = db.get(models.Employee, employee_id)
    if not employee:
        raise HTTPException(status_code=404, detail="Employee not found")
    advance_total = sum(a.emi for a in employee.advances)
    return payroll_engine.compute_pay(employee, rates, matrix, advance_total)
