from datetime import date

from pydantic import BaseModel, ConfigDict


class ChssSlab(BaseModel):
    upto: int
    amt: float


class RateBookSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    da_percent: float
    hra_x: float
    hra_y: float
    hra_z: float
    ta_high: float
    ta_mid: float
    ta_low: float
    nps_employee: float
    nps_employer: float
    professional_tax: float
    contract_tds: float
    gslis_a: float
    gslis_b: float
    gslis_c: float
    gslis_d: float
    frs_a: float
    frs_b: float
    frs_c: float
    frs_d: float
    chss_slabs: list[ChssSlab]


class RateBookUpdate(BaseModel):
    da_percent: float | None = None
    hra_x: float | None = None
    hra_y: float | None = None
    hra_z: float | None = None
    ta_high: float | None = None
    ta_mid: float | None = None
    ta_low: float | None = None
    nps_employee: float | None = None
    nps_employer: float | None = None
    professional_tax: float | None = None
    contract_tds: float | None = None
    gslis_a: float | None = None
    gslis_b: float | None = None
    gslis_c: float | None = None
    gslis_d: float | None = None
    frs_a: float | None = None
    frs_b: float | None = None
    frs_c: float | None = None
    frs_d: float | None = None
    chss_slabs: list[ChssSlab] | None = None


class PayLevelSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    level: int
    entry_pay: int


class EmployeeBase(BaseModel):
    name: str
    designation: str
    level: int
    matrix_index: int
    group: str
    dob: date
    doj: date
    dor: date
    increment_month: str
    pan: str
    aadhaar: str
    pension_scheme: str
    pran: str
    bank_account: str
    ifsc: str
    city_class: str = "X"
    divyang: bool = False
    regime: str = "new"
    gpf_subscription: float = 0
    lwp_days: int = 0
    status: str = "Active"


class EmployeeCreate(EmployeeBase):
    id: str


class EmployeeUpdate(BaseModel):
    name: str | None = None
    designation: str | None = None
    level: int | None = None
    matrix_index: int | None = None
    group: str | None = None
    dob: date | None = None
    doj: date | None = None
    dor: date | None = None
    increment_month: str | None = None
    pan: str | None = None
    aadhaar: str | None = None
    pension_scheme: str | None = None
    pran: str | None = None
    bank_account: str | None = None
    ifsc: str | None = None
    city_class: str | None = None
    divyang: bool | None = None
    regime: str | None = None
    gpf_subscription: float | None = None
    lwp_days: int | None = None
    status: str | None = None


class EmployeeSchema(EmployeeBase):
    model_config = ConfigDict(from_attributes=True)
    id: str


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
    stage: str


class PayComponent(BaseModel):
    head: str
    amt: float


class TaxProjection(BaseModel):
    taxable: float
    tax: float
    cess: float
    total: float


class PayslipSchema(BaseModel):
    employee_id: str
    basic_full: float
    basic: float
    da: float
    hra: float
    ta: float
    earnings: list[PayComponent]
    gross: float
    deductions: list[PayComponent]
    total_deductions: float
    net: float
    nps_employee: float
    nps_employer: float
    gpf: float
    monthly_tds: float
    annual_gross: float
    tax: TaxProjection
