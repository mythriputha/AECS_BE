"""Creates tables (if missing) and seeds the rate book, pay levels, and a
handful of sample records so the API has something to serve out of the box.

Run once after pointing DATABASE_URL at a real database:
    python scripts/seed.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import models
from app.database import Base, SessionLocal, engine

LEVEL_ENTRY = {
    1: 18000, 2: 19900, 3: 21700, 4: 25500, 5: 29200, 6: 35400, 7: 44900,
    8: 47600, 9: 53100, 10: 56100, 11: 67700, 12: 78800, 13: 123100,
}

CHSS_SLABS = [
    {"upto": 5, "amt": 250}, {"upto": 6, "amt": 450},
    {"upto": 11, "amt": 650}, {"upto": 13, "amt": 1000},
]

SAMPLE_EMPLOYEES = [
    dict(id="AECS1001", name="Ravindra Rao", designation="Principal", level=12, matrix_index=8,
         group="A", dob="1968-03-11", doj="1996-06-15", dor="2028-03-28", increment_month="January",
         pan="ABCPD1000K", aadhaar="XXXX XXXX 4000", pension_scheme="GPF", pran="GPF/AECS/300",
         bank_account="SBI ····6000", ifsc="SBIN0020123", city_class="X", divyang=False,
         regime="old", gpf_subscription=3000, lwp_days=0, status="Active"),
    dict(id="AECS1002", name="Sunitha Sharma", designation="Vice Principal", level=11, matrix_index=6,
         group="A", dob="1972-07-12", doj="2001-06-15", dor="2032-07-28", increment_month="July",
         pan="ABCPD1001L", aadhaar="XXXX XXXX 4001", pension_scheme="GPF", pran="GPF/AECS/301",
         bank_account="SBI ····6013", ifsc="SBIN0020123", city_class="X", divyang=False,
         regime="new", gpf_subscription=3500, lwp_days=0, status="Active"),
    dict(id="AECS1003", name="Prakash Reddy", designation="PGT", level=8, matrix_index=10,
         group="B", dob="1980-01-13", doj="2005-06-15", dor="2040-01-28", increment_month="January",
         pan="ABCPD1002M", aadhaar="XXXX XXXX 4002", pension_scheme="NPS", pran="11000200074",
         bank_account="SBI ····6026", ifsc="SBIN0020123", city_class="X", divyang=False,
         regime="new", gpf_subscription=0, lwp_days=2, status="Active"),
    dict(id="AECS1004", name="Lakshmi Nair", designation="TGT", level=7, matrix_index=12,
         group="B", dob="1975-05-14", doj="2008-06-15", dor="2035-05-28", increment_month="July",
         pan="ABCPD1003N", aadhaar="XXXX XXXX 4003", pension_scheme="NPS", pran="11000200111",
         bank_account="SBI ····6039", ifsc="SBIN0020123", city_class="X", divyang=True,
         regime="old", gpf_subscription=0, lwp_days=0, status="Active"),
    dict(id="AECS1005", name="Venkat Iyer", designation="Lab Assistant", level=4, matrix_index=15,
         group="C", dob="1985-09-15", doj="2010-06-15", dor="2045-09-28", increment_month="January",
         pan="ABCPD1004P", aadhaar="XXXX XXXX 4004", pension_scheme="NPS", pran="11000200148",
         bank_account="SBI ····6052", ifsc="SBIN0020123", city_class="X", divyang=False,
         regime="new", gpf_subscription=0, lwp_days=0, status="Active"),
]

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


def seed():
    from datetime import date

    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if not db.get(models.RateBook, 1):
            db.add(models.RateBook(
                id=1, da_percent=55, hra_x=30, hra_y=20, hra_z=10,
                ta_high=7200, ta_mid=3600, ta_low=1350,
                nps_employee=10, nps_employer=14, professional_tax=200, contract_tds=10,
                gslis_a=480, gslis_b=240, gslis_c=120, gslis_d=60,
                frs_a=100, frs_b=75, frs_c=50, frs_d=25,
                chss_slabs=CHSS_SLABS,
            ))

        for level, entry_pay in LEVEL_ENTRY.items():
            if not db.get(models.PayLevel, level):
                db.add(models.PayLevel(level=level, entry_pay=entry_pay))

        db.commit()

        for row in SAMPLE_EMPLOYEES:
            if not db.get(models.Employee, row["id"]):
                row = {**row, "dob": date.fromisoformat(row["dob"]),
                       "doj": date.fromisoformat(row["doj"]), "dor": date.fromisoformat(row["dor"])}
                db.add(models.Employee(**row))
        db.commit()

        for row in SAMPLE_ADVANCES:
            exists = db.query(models.Advance).filter_by(employee_id=row["employee_id"], type=row["type"]).first()
            if not exists:
                db.add(models.Advance(**row))

        for row in SAMPLE_CONTRACT_TEACHERS:
            if not db.get(models.ContractTeacher, row["id"]):
                db.add(models.ContractTeacher(**row))

        db.commit()
        print("Seed complete.")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
