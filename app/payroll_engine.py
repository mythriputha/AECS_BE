"""Pay computation ported from the AECS_FE React app (aecs-payroll-app.jsx)
so the backend and the UI agree on how a pay slip is built."""

import math

from app import models, schemas

CELLS = 40

TAX_RULES = {
    "new": {
        "label": "New regime (default, s.115BAC)",
        "standard_deduction": 75000,
        "rebate_limit": 1_200_000,
        "rebate_max": 60_000,
        "cess": 4,
        "slabs": [
            (400_000, 0), (800_000, 5), (1_200_000, 10), (1_600_000, 15),
            (2_000_000, 20), (2_400_000, 25), (math.inf, 30),
        ],
    },
    "old": {
        "label": "Old regime (with exemptions)",
        "standard_deduction": 50_000,
        "rebate_limit": 500_000,
        "rebate_max": 12_500,
        "cess": 4,
        "slabs": [(250_000, 0), (500_000, 5), (1_000_000, 20), (math.inf, 30)],
    },
}


def build_pay_matrix(entry_pay_by_level: dict[int, int]) -> dict[int, list[int]]:
    """40 stages of 3% progression, rounded up to the next Rs.100 — same rule as PAY_MATRIX in the FE."""
    matrix: dict[int, list[int]] = {}
    for level, entry in entry_pay_by_level.items():
        row = [entry]
        for _ in range(1, CELLS):
            row.append(math.ceil((row[-1] * 1.03) / 100) * 100)
        matrix[level] = row
    return matrix


def basic_of(matrix: dict[int, list[int]], level: int, index: int) -> int:
    row = matrix.get(level)
    if not row or index < 1 or index > len(row):
        return 0
    return row[index - 1]


def group_of(level: int) -> str:
    if level >= 10:
        return "A"
    if level >= 7:
        return "B"
    if level >= 3:
        return "C"
    return "D"


def ta_rate(level: int, rates: models.RateBook) -> float:
    if level >= 9:
        return rates.ta_high
    if level >= 3:
        return rates.ta_mid
    return rates.ta_low


def chss_rate(level: int, rates: models.RateBook) -> float:
    slabs = sorted(rates.chss_slabs, key=lambda s: s["upto"])
    for slab in slabs:
        if level <= slab["upto"]:
            return slab["amt"]
    return slabs[-1]["amt"] if slabs else 0


def compute_tax(gross_annual: float, regime: str, chapter_via: float = 0, exemptions: float = 0) -> schemas.TaxProjection:
    rule = TAX_RULES[regime]
    taxable = max(
        0.0,
        gross_annual - rule["standard_deduction"] - ((chapter_via + exemptions) if regime == "old" else 0),
    )
    tax = 0.0
    prev = 0.0
    for ceiling, rate in rule["slabs"]:
        if taxable > prev:
            tax += (min(taxable, ceiling) - prev) * rate / 100
        prev = ceiling
        if taxable <= ceiling:
            break
    if taxable <= rule["rebate_limit"]:
        tax = max(0.0, tax - rule["rebate_max"])
    cess = tax * rule["cess"] / 100
    return schemas.TaxProjection(taxable=round(taxable), tax=round(tax), cess=round(cess), total=round(tax + cess))


def compute_pay(
    employee: models.Employee,
    rates: models.RateBook,
    matrix: dict[int, list[int]],
    advance_emi_total: float = 0,
) -> schemas.PayslipSchema:
    days_in_month = 30
    basic_full = basic_of(matrix, employee.level, employee.matrix_index)
    factor = (days_in_month - (employee.lwp_days or 0)) / days_in_month

    basic = round(basic_full * factor)
    da = round(basic * rates.da_percent / 100)
    hra_pct = {"X": rates.hra_x, "Y": rates.hra_y, "Z": rates.hra_z}[employee.city_class]
    hra = round(basic * hra_pct / 100)
    ta_base = ta_rate(employee.level, rates) * (2 if employee.divyang else 1)
    ta = round(ta_base + ta_base * rates.da_percent / 100)

    earnings = [
        schemas.PayComponent(head="Basic Pay", amt=basic),
        schemas.PayComponent(head=f"Dearness Allowance @ {rates.da_percent}%", amt=da),
        schemas.PayComponent(head=f"HRA @ {hra_pct}% (Class {employee.city_class})", amt=hra),
        schemas.PayComponent(
            head="Transport Allowance (double — divyang)" if employee.divyang else "Transport Allowance",
            amt=ta,
        ),
    ]
    gross = sum(e.amt for e in earnings)

    nps = round((basic + da) * rates.nps_employee / 100) if employee.pension_scheme == "NPS" else 0
    nps_employer = round((basic + da) * rates.nps_employer / 100) if employee.pension_scheme == "NPS" else 0
    gpf = employee.gpf_subscription if employee.pension_scheme == "GPF" else 0
    chss = chss_rate(employee.level, rates)
    group_gslis = {"A": rates.gslis_a, "B": rates.gslis_b, "C": rates.gslis_c, "D": rates.gslis_d}
    group_frs = {"A": rates.frs_a, "B": rates.frs_b, "C": rates.frs_c, "D": rates.frs_d}
    gslis = group_gslis[employee.group]
    frs = group_frs[employee.group]
    ptax = rates.professional_tax

    annual_gross = gross * 12
    chapter_via = 150_000 if employee.regime == "old" else 0
    exemptions = hra * 12 * 0.6 if employee.regime == "old" else 0
    tax_calc = compute_tax(annual_gross, employee.regime, chapter_via, exemptions)
    monthly_tds = round(tax_calc.total / 12)

    deductions = []
    if nps:
        deductions.append(schemas.PayComponent(head="NPS — employee contribution", amt=nps))
    if gpf:
        deductions.append(schemas.PayComponent(head="GPF subscription", amt=gpf))
    deductions += [
        schemas.PayComponent(head="CHSS", amt=chss),
        schemas.PayComponent(head="GSLIS", amt=gslis),
        schemas.PayComponent(head="FRS", amt=frs),
        schemas.PayComponent(head="Professional Tax", amt=ptax),
        schemas.PayComponent(head="Income Tax (TDS)", amt=monthly_tds),
    ]
    if advance_emi_total:
        deductions.append(schemas.PayComponent(head="Advance recovery", amt=advance_emi_total))
    total_ded = sum(d.amt for d in deductions)

    return schemas.PayslipSchema(
        employee_id=employee.id,
        basic_full=basic_full,
        basic=basic,
        da=da,
        hra=hra,
        ta=ta,
        earnings=earnings,
        gross=gross,
        deductions=deductions,
        total_deductions=total_ded,
        net=gross - total_ded,
        nps_employee=nps,
        nps_employer=nps_employer,
        gpf=gpf,
        monthly_tds=monthly_tds,
        annual_gross=annual_gross,
        tax=tax_calc,
    )
