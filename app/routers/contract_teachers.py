from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models, schemas
from app.auth import get_current_user
from app.database import get_db
from app.deps import get_current_rate_book

router = APIRouter(prefix="/api/contract-teachers", tags=["contract-teachers"], dependencies=[Depends(get_current_user)])


def _pay(c: models.ContractTeacher, contract_tds: float) -> dict:
    gross = c.rate * c.hours if c.mode == "Hourly" else round(c.rate - (c.rate / 30) * c.leave_days)
    tds = round(gross * contract_tds / 100)
    return {"gross": gross, "tds": tds, "net": gross - tds}


@router.get("")
def list_contract_teachers(db: Session = Depends(get_db), rates=Depends(get_current_rate_book)):
    teachers = db.scalars(select(models.ContractTeacher)).all()
    return [
        {**schemas.ContractTeacherSchema.model_validate(t).model_dump(), **_pay(t, rates.contract_tds)}
        for t in teachers
    ]


@router.post("", response_model=schemas.ContractTeacherSchema, status_code=201)
def create_contract_teacher(payload: schemas.ContractTeacherCreate, db: Session = Depends(get_db)):
    if db.get(models.ContractTeacher, payload.id):
        raise HTTPException(status_code=409, detail=f"Contract teacher {payload.id} already exists")
    teacher = models.ContractTeacher(**payload.model_dump())
    db.add(teacher)
    db.commit()
    db.refresh(teacher)
    return teacher


@router.put("/{teacher_id}", response_model=schemas.ContractTeacherSchema)
def update_contract_teacher(teacher_id: str, payload: schemas.ContractTeacherUpdate, db: Session = Depends(get_db)):
    teacher = db.get(models.ContractTeacher, teacher_id)
    if not teacher:
        raise HTTPException(status_code=404, detail="Contract teacher not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(teacher, field, value)
    db.commit()
    db.refresh(teacher)
    return teacher


@router.delete("/{teacher_id}", status_code=204)
def delete_contract_teacher(teacher_id: str, db: Session = Depends(get_db)):
    teacher = db.get(models.ContractTeacher, teacher_id)
    if not teacher:
        raise HTTPException(status_code=404, detail="Contract teacher not found")
    db.delete(teacher)
    db.commit()
