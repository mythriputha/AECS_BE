from datetime import date, datetime

from pydantic import BaseModel, ConfigDict


class ChssSlab(BaseModel):
    upto: int
    amt: float


class HraRates(BaseModel):
    X: float
    Y: float
    Z: float


class TaRates(BaseModel):
    high: float
    mid: float
    low: float


class GroupRates(BaseModel):
    A: float
    B: float
    C: float
    D: float


class RateBookSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    effective_from: date
    da_percent: float
    hra: HraRates
    ta: TaRates
    chss: list[ChssSlab]
    gslis: GroupRates
    frs: GroupRates
    nps_employee: float
    nps_employer: float
    professional_tax: float
    contract_tds: float
    created_at: datetime


class RateBookCreate(BaseModel):
    """Creates a new versioned rate book. Copy the current one and adjust as needed."""

    effective_from: date
    da_percent: float
    hra: HraRates
    ta: TaRates
    chss: list[ChssSlab]
    gslis: GroupRates
    frs: GroupRates
    nps_employee: float
    nps_employer: float
    professional_tax: float
    contract_tds: float


class PayLevelEntrySchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    level: int
    entry_pay: int


class EmployeeBase(BaseModel):
    name: str
    designation: str
    level: int
    matrix_index: int
    dob: date
    doj: date
    dor: date
    increment_month: str
    pan: str
    aadhaar: str
    pension_scheme: str
    pran_or_gpf_no: str
    bank_account_no: str
    ifsc: str
    city_class: str = "X"
    divyang: bool = False
    tax_regime: str = "new"
    gpf_subscription: int = 0
    mobile: str | None = None
    email: str | None = None
    status: str = "Active"


class EmployeeCreate(EmployeeBase):
    id: str


class EmployeeUpdate(BaseModel):
    name: str | None = None
    designation: str | None = None
    level: int | None = None
    matrix_index: int | None = None
    dob: date | None = None
    doj: date | None = None
    dor: date | None = None
    increment_month: str | None = None
    pan: str | None = None
    aadhaar: str | None = None
    pension_scheme: str | None = None
    pran_or_gpf_no: str | None = None
    bank_account_no: str | None = None
    ifsc: str | None = None
    city_class: str | None = None
    divyang: bool | None = None
    tax_regime: str | None = None
    gpf_subscription: int | None = None
    mobile: str | None = None
    email: str | None = None
    status: str | None = None


class EmployeeSchema(EmployeeBase):
    model_config = ConfigDict(from_attributes=True)
    id: str
    group: str  # derived from level, not stored


class AdvanceBase(BaseModel):
    employee_id: str
    type: str
    sanctioned: float
    outstanding: float
    emi: float
    paid_installments: int = 0
    total_installments: int


class AdvanceCreate(AdvanceBase):
    pass


class AdvanceUpdate(BaseModel):
    type: str | None = None
    sanctioned: float | None = None
    outstanding: float | None = None
    emi: float | None = None
    paid_installments: int | None = None
    total_installments: int | None = None


class AdvanceSchema(AdvanceBase):
    model_config = ConfigDict(from_attributes=True)
    id: int


class ContractTeacherBase(BaseModel):
    name: str
    subject: str
    mode: str
    rate: float
    hours: float = 0
    leave_days: int = 0
    pan: str
    bank_account: str


class ContractTeacherCreate(ContractTeacherBase):
    id: str


class ContractTeacherUpdate(BaseModel):
    name: str | None = None
    subject: str | None = None
    mode: str | None = None
    rate: float | None = None
    hours: float | None = None
    leave_days: int | None = None
    pan: str | None = None
    bank_account: str | None = None


class ContractTeacherSchema(ContractTeacherBase):
    model_config = ConfigDict(from_attributes=True)
    id: str


class PayrollRunSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    period: str
    status: str
    rate_book_id: int | None
    created_at: datetime
    approved_at: datetime | None


class PayrollRunLeaveEntry(BaseModel):
    employee_id: str
    lwp_days: int


class PayrollRunLeaveSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    payroll_run_id: int
    employee_id: str
    lwp_days: int


class UserSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    username: str
    full_name: str
    role: str
    can_approve_bills: bool
    is_active: bool


class TokenSchema(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserSchema


class PayComponent(BaseModel):
    head: str
    amount: float


class PayslipSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    payroll_run_id: int
    employee_id: str
    basic: float
    basic_full: float
    da: float
    hra: float
    ta: float
    gross: float
    earnings: list[PayComponent]
    deductions: list[PayComponent]
    total_deductions: float
    net: float
    nps: float
    nps_employer: float
    gpf: float
    itds: float
    annual_gross: float
    taxable: float
    tax: float
    cess: float
    tax_total: float
    lwp_days: int
    computed_at: datetime
