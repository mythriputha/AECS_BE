from sqlalchemy import Boolean, Date, Float, ForeignKey, Integer, JSON, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class RateBook(Base):
    """Singleton row (id=1) — every allowance/deduction rate, editable from the UI."""

    __tablename__ = "rate_book"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    da_percent: Mapped[float] = mapped_column(Float, default=55)
    hra_x: Mapped[float] = mapped_column(Float, default=30)
    hra_y: Mapped[float] = mapped_column(Float, default=20)
    hra_z: Mapped[float] = mapped_column(Float, default=10)
    ta_high: Mapped[float] = mapped_column(Float, default=7200)
    ta_mid: Mapped[float] = mapped_column(Float, default=3600)
    ta_low: Mapped[float] = mapped_column(Float, default=1350)
    nps_employee: Mapped[float] = mapped_column(Float, default=10)
    nps_employer: Mapped[float] = mapped_column(Float, default=14)
    professional_tax: Mapped[float] = mapped_column(Float, default=200)
    contract_tds: Mapped[float] = mapped_column(Float, default=10)
    gslis_a: Mapped[float] = mapped_column(Float, default=480)
    gslis_b: Mapped[float] = mapped_column(Float, default=240)
    gslis_c: Mapped[float] = mapped_column(Float, default=120)
    gslis_d: Mapped[float] = mapped_column(Float, default=60)
    frs_a: Mapped[float] = mapped_column(Float, default=100)
    frs_b: Mapped[float] = mapped_column(Float, default=75)
    frs_c: Mapped[float] = mapped_column(Float, default=50)
    frs_d: Mapped[float] = mapped_column(Float, default=25)
    # [{"upto": 5, "amt": 250}, ...] — slab applies to "level <= upto"
    chss_slabs: Mapped[list] = mapped_column(JSON, default=list)


class PayLevel(Base):
    """VII CPC pay level entry point. The 40-cell matrix is derived from this at 3%/stage."""

    __tablename__ = "pay_levels"

    level: Mapped[int] = mapped_column(Integer, primary_key=True)
    entry_pay: Mapped[int] = mapped_column(Integer)


class Employee(Base):
    __tablename__ = "employees"

    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    designation: Mapped[str] = mapped_column(String(80))
    level: Mapped[int] = mapped_column(Integer)
    matrix_index: Mapped[int] = mapped_column(Integer)
    group: Mapped[str] = mapped_column(String(1))  # A / B / C / D
    dob: Mapped[str] = mapped_column(Date)
    doj: Mapped[str] = mapped_column(Date)
    dor: Mapped[str] = mapped_column(Date)
    increment_month: Mapped[str] = mapped_column(String(10))
    pan: Mapped[str] = mapped_column(String(10))
    aadhaar: Mapped[str] = mapped_column(String(20))
    pension_scheme: Mapped[str] = mapped_column(String(3))  # NPS / GPF
    pran: Mapped[str] = mapped_column(String(30))
    bank_account: Mapped[str] = mapped_column(String(30))
    ifsc: Mapped[str] = mapped_column(String(11))
    city_class: Mapped[str] = mapped_column(String(1), default="X")  # X / Y / Z
    divyang: Mapped[bool] = mapped_column(Boolean, default=False)
    regime: Mapped[str] = mapped_column(String(3), default="new")  # old / new
    gpf_subscription: Mapped[float] = mapped_column(Float, default=0)
    lwp_days: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(20), default="Active")

    advances: Mapped[list["Advance"]] = relationship(back_populates="employee", cascade="all, delete-orphan")


class Advance(Base):
    __tablename__ = "advances"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    employee_id: Mapped[str] = mapped_column(ForeignKey("employees.id"))
    type: Mapped[str] = mapped_column(String(60))
    sanctioned: Mapped[float] = mapped_column(Float)
    outstanding: Mapped[float] = mapped_column(Float)
    emi: Mapped[float] = mapped_column(Float)
    paid_installments: Mapped[int] = mapped_column(Integer, default=0)
    total_installments: Mapped[int] = mapped_column(Integer)

    employee: Mapped["Employee"] = relationship(back_populates="advances")


class ContractTeacher(Base):
    __tablename__ = "contract_teachers"

    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    name: Mapped[str] = mapped_column(String(120))
    subject: Mapped[str] = mapped_column(String(80))
    mode: Mapped[str] = mapped_column(String(15))  # Hourly / Consolidated
    rate: Mapped[float] = mapped_column(Float)
    hours: Mapped[float] = mapped_column(Float, default=0)
    leave_days: Mapped[int] = mapped_column(Integer, default=0)
    pan: Mapped[str] = mapped_column(String(10))
    bank_account: Mapped[str] = mapped_column(String(30))


class PayrollRun(Base):
    """One row per salary month, tracking which stage the run is at."""

    __tablename__ = "payroll_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    period: Mapped[str] = mapped_column(String(10), unique=True)  # e.g. "2026-07"
    stage: Mapped[str] = mapped_column(String(20), default="leave_import")
    # leave_import -> computed -> exceptions_reviewed -> approved -> disbursed
