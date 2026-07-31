import datetime as dt

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, JSON, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

# NOTE: employees, pay_level_entries, payroll_runs, payroll_run_leave,
# payslips and rate_books mirror an existing, already-populated schema in
# the shared "AECS" database — column names/types here match it exactly so
# Alembic autogenerate produces no ALTERs against that data. advances,
# contract_teachers and users are new tables added alongside it.


class RateBook(Base):
    """Versioned rate book — a new row per revision, selected by effective_from."""

    __tablename__ = "rate_books"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    effective_from: Mapped[dt.date] = mapped_column(Date)
    da_percent: Mapped[int] = mapped_column(Integer)
    hra: Mapped[dict] = mapped_column(JSON)  # {"X": 30, "Y": 20, "Z": 10}
    ta: Mapped[dict] = mapped_column(JSON)  # {"high": 7200, "mid": 3600, "low": 1350}
    chss: Mapped[list] = mapped_column(JSON)  # [{"upto": 5, "amt": 250}, ...]
    gslis: Mapped[dict] = mapped_column(JSON)  # {"A": 480, "B": 240, "C": 120, "D": 60}
    frs: Mapped[dict] = mapped_column(JSON)  # {"A": 100, "B": 75, "C": 50, "D": 25}
    nps_employee: Mapped[int] = mapped_column(Integer)
    nps_employer: Mapped[int] = mapped_column(Integer)
    professional_tax: Mapped[int] = mapped_column(Integer)
    contract_tds: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, server_default=func.now())


class PayLevelEntry(Base):
    """VII CPC pay level entry point. The 40-cell matrix is derived from this at 3%/stage."""

    __tablename__ = "pay_level_entries"

    level: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    entry_pay: Mapped[int] = mapped_column(Integer)


class Employee(Base):
    __tablename__ = "employees"

    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    designation: Mapped[str] = mapped_column(String(80))
    level: Mapped[int] = mapped_column(Integer)
    matrix_index: Mapped[int] = mapped_column(Integer)
    dob: Mapped[dt.date] = mapped_column(Date)
    doj: Mapped[dt.date] = mapped_column(Date)
    dor: Mapped[dt.date] = mapped_column(Date)
    increment_month: Mapped[str] = mapped_column(String(20))
    pan: Mapped[str] = mapped_column(String(10))
    aadhaar: Mapped[str] = mapped_column(String(20))
    pension_scheme: Mapped[str] = mapped_column(String(3))  # NPS / GPF
    pran_or_gpf_no: Mapped[str] = mapped_column(String(40))
    bank_account_no: Mapped[str] = mapped_column(String(40))
    ifsc: Mapped[str] = mapped_column(String(11))
    city_class: Mapped[str] = mapped_column(String(1))  # X / Y / Z
    divyang: Mapped[bool] = mapped_column(Boolean)
    tax_regime: Mapped[str] = mapped_column(String(3))  # old / new
    gpf_subscription: Mapped[int] = mapped_column(Integer)
    mobile: Mapped[str | None] = mapped_column(String(15), nullable=True)
    email: Mapped[str | None] = mapped_column(String(120), nullable=True)
    status: Mapped[str] = mapped_column(String(10))

    advances: Mapped[list["Advance"]] = relationship(back_populates="employee", cascade="all, delete-orphan")


class PayrollRun(Base):
    __tablename__ = "payroll_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    period: Mapped[str] = mapped_column(String(20))  # e.g. "2026-07"
    status: Mapped[str] = mapped_column(String(20))
    rate_book_id: Mapped[int | None] = mapped_column(ForeignKey("rate_books.id"), nullable=True)
    created_at: Mapped[dt.datetime] = mapped_column(DateTime, server_default=func.now())
    approved_at: Mapped[dt.datetime | None] = mapped_column(DateTime, nullable=True)


class PayrollRunLeave(Base):
    __tablename__ = "payroll_run_leave"
    __table_args__ = (UniqueConstraint("payroll_run_id", "employee_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    payroll_run_id: Mapped[int] = mapped_column(ForeignKey("payroll_runs.id"))
    employee_id: Mapped[str] = mapped_column(ForeignKey("employees.id"))
    lwp_days: Mapped[int] = mapped_column(Integer)


class Payslip(Base):
    __tablename__ = "payslips"
    __table_args__ = (UniqueConstraint("payroll_run_id", "employee_id"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    payroll_run_id: Mapped[int] = mapped_column(ForeignKey("payroll_runs.id"))
    employee_id: Mapped[str] = mapped_column(ForeignKey("employees.id"))
    basic: Mapped[int] = mapped_column(Integer)
    basic_full: Mapped[int] = mapped_column(Integer)
    da: Mapped[int] = mapped_column(Integer)
    hra: Mapped[int] = mapped_column(Integer)
    ta: Mapped[int] = mapped_column(Integer)
    gross: Mapped[int] = mapped_column(Integer)
    earnings: Mapped[list] = mapped_column(JSON)  # [{"head": ..., "amount": ...}]
    deductions: Mapped[list] = mapped_column(JSON)
    total_deductions: Mapped[int] = mapped_column(Integer)
    net: Mapped[int] = mapped_column(Integer)
    nps: Mapped[int] = mapped_column(Integer)
    nps_employer: Mapped[int] = mapped_column(Integer)
    gpf: Mapped[int] = mapped_column(Integer)
    itds: Mapped[int] = mapped_column(Integer)
    annual_gross: Mapped[int] = mapped_column(Integer)
    taxable: Mapped[int] = mapped_column(Integer)
    tax: Mapped[int] = mapped_column(Integer)
    cess: Mapped[int] = mapped_column(Integer)
    tax_total: Mapped[int] = mapped_column(Integer)
    lwp_days: Mapped[int] = mapped_column(Integer)
    computed_at: Mapped[dt.datetime] = mapped_column(DateTime, server_default=func.now())


# ---- Additive tables (not in the pre-existing schema) ----------------------


class Advance(Base):
    __tablename__ = "advances"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    employee_id: Mapped[str] = mapped_column(ForeignKey("employees.id"))
    type: Mapped[str] = mapped_column(String(60))
    sanctioned: Mapped[float] = mapped_column(Integer)
    outstanding: Mapped[float] = mapped_column(Integer)
    emi: Mapped[float] = mapped_column(Integer)
    paid_installments: Mapped[int] = mapped_column(Integer, default=0)
    total_installments: Mapped[int] = mapped_column(Integer)

    employee: Mapped["Employee"] = relationship(back_populates="advances")


class ContractTeacher(Base):
    __tablename__ = "contract_teachers"

    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    subject: Mapped[str] = mapped_column(String(80))
    mode: Mapped[str] = mapped_column(String(15))  # Hourly / Consolidated
    rate: Mapped[float] = mapped_column(Integer)
    hours: Mapped[float] = mapped_column(Integer, default=0)
    leave_days: Mapped[int] = mapped_column(Integer, default=0)
    pan: Mapped[str] = mapped_column(String(10))
    bank_account: Mapped[str] = mapped_column(String(30))


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(60), unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(120))
    hashed_password: Mapped[str] = mapped_column(String(120))
    role: Mapped[str] = mapped_column(String(30), default="Read only")
    can_approve_bills: Mapped[bool] = mapped_column(Boolean, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
