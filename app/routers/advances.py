from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models, schemas
from app.auth import get_current_user
from app.database import get_db

router = APIRouter(prefix="/api/advances", tags=["advances"], dependencies=[Depends(get_current_user)])


@router.get("", response_model=list[schemas.AdvanceSchema])
def list_advances(employee_id: str | None = None, db: Session = Depends(get_db)):
    stmt = select(models.Advance)
    if employee_id:
        stmt = stmt.where(models.Advance.employee_id == employee_id)
    return db.scalars(stmt).all()


@router.post("", response_model=schemas.AdvanceSchema, status_code=201)
def create_advance(payload: schemas.AdvanceCreate, db: Session = Depends(get_db)):
    if not db.get(models.Employee, payload.employee_id):
        raise HTTPException(status_code=404, detail="Employee not found")
    advance = models.Advance(**payload.model_dump())
    db.add(advance)
    db.commit()
    db.refresh(advance)
    return advance


@router.put("/{advance_id}", response_model=schemas.AdvanceSchema)
def update_advance(advance_id: int, payload: schemas.AdvanceUpdate, db: Session = Depends(get_db)):
    advance = db.get(models.Advance, advance_id)
    if not advance:
        raise HTTPException(status_code=404, detail="Advance not found")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(advance, field, value)
    db.commit()
    db.refresh(advance)
    return advance


@router.delete("/{advance_id}", status_code=204)
def delete_advance(advance_id: int, db: Session = Depends(get_db)):
    advance = db.get(models.Advance, advance_id)
    if not advance:
        raise HTTPException(status_code=404, detail="Advance not found")
    db.delete(advance)
    db.commit()
