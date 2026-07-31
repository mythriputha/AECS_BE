"""Adds the tables this backend introduces on top of the existing, already
populated AECS schema (employees, rate_books, pay_level_entries,
payroll_runs, payroll_run_leave, payslips are left untouched): sample
advances, contract teachers, and login users.

Run after `alembic upgrade head`:
    python scripts/seed.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import models
from app.auth import hash_password
from app.database import Base, SessionLocal, engine

SAMPLE_ADVANCES = [
    dict(employee_id="AECS1001", type="House Building Advance", sanctioned=1_500_000,
         outstanding=842_000, emi=12_500, paid_installments=53, total_installments=120),
    dict(employee_id="AECS1003", type="Computer Advance", sanctioned=50_000,
         outstanding=18_000, emi=2_000, paid_installments=16, total_installments=25),
]

SAMPLE_CONTRACT_TEACHERS = [
    dict(id="CT201", name="Arun Kumar", subject="Mathematics", mode="Hourly", rate=400,
         hours=62, leave_days=0, pan="DEFPT2000Q", bank_account="SBI ····7100"),
    dict(id="CT202", name="Vasantha Menon", subject="English", mode="Consolidated", rate=22000,
         hours=0, leave_days=2, pan="DEFPT2001R", bank_account="SBI ····7107"),
]

SAMPLE_USERS = [
    dict(username="principal", full_name="Principal", password="ChangeMe@123",
         role="Approver", can_approve_bills=True),
    dict(username="headclerk", full_name="Head Clerk", password="ChangeMe@123",
         role="Payroll operator", can_approve_bills=False),
    dict(username="accountant", full_name="Accountant", password="ChangeMe@123",
         role="Payroll operator", can_approve_bills=False),
    dict(username="udc", full_name="UDC (Establishment)", password="ChangeMe@123",
         role="Data entry", can_approve_bills=False),
    dict(username="vendor", full_name="Vendor support", password="ChangeMe@123",
         role="Read only", can_approve_bills=False),
]


def seed():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if db.query(models.Employee).count() == 0:
            print("Warning: employees table is empty — advances reference employee IDs that don't exist yet.")

        for row in SAMPLE_ADVANCES:
            exists = db.query(models.Advance).filter_by(employee_id=row["employee_id"], type=row["type"]).first()
            if not exists and db.get(models.Employee, row["employee_id"]):
                db.add(models.Advance(**row))

        for row in SAMPLE_CONTRACT_TEACHERS:
            if not db.get(models.ContractTeacher, row["id"]):
                db.add(models.ContractTeacher(**row))

        db.commit()

        for row in SAMPLE_USERS:
            if not db.query(models.User).filter_by(username=row["username"]).first():
                db.add(models.User(
                    username=row["username"], full_name=row["full_name"],
                    hashed_password=hash_password(row["password"]),
                    role=row["role"], can_approve_bills=row["can_approve_bills"],
                ))
        db.commit()

        print("Seed complete. Default login: principal / ChangeMe@123 (change in production).")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
