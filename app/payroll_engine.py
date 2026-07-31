"""Pay computation ported from the AECS_FE React app (aecs-payroll-app.jsx),
shaped to match the persisted rate_books / payslips schema."""

import math

from app import models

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


def ta_rate(level: int, rate_book: models.RateBook) -> float:
    if level >= 9:
        return rate_book.ta["high"]
    if level >= 3:
        return rate_book.ta["mid"]
    return rate_book.ta["low"]


def chss_rate(level: int, rate_book: models.RateBook) -> float:
    slabs = sorted(rate_book.chss, key=lambda s: s["upto"])
    for slab in slabs:
        if level <= slab["upto"]:
            return slab["amt"]
    return slabs[-1]["amt"] if slabs else 0


def compute_tax(gross_annual: float, regime: str, chapter_via: float = 0, exemptions: float = 0) -> dict:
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
    return {"taxable": round(taxable), "tax": round(tax), "cess": round(cess), "total": round(tax + cess)}


def compute_pay(
    employee: models.Employee,
    rate_book: models.RateBook,
    matrix: dict[int, list[int]],
    lwp_days: int = 0,
    advance_emi_total: float = 0,
) -> dict:
    """Returns a dict shaped exactly like a `payslips` row (minus run/employee ids)."""
    days_in_month = 30
    basic_full = basic_of(matrix, employee.level, employee.matrix_index)
    factor = (days_in_month - (lwp_days or 0)) / days_in_month

    basic = round(basic_full * factor)
    da = round(basic * rate_book.da_percent / 100)
    hra_pct = rate_book.hra[employee.city_class]
    hra = round(basic * hra_pct / 100)
    ta_base = ta_rate(employee.level, rate_book) * (2 if employee.divyang else 1)
    ta = round(ta_base + ta_base * rate_book.da_percent / 100)

    earnings = [
        {"head": "Basic Pay", "amount": basic},
        {"head": f"Dearness Allowance @ {rate_book.da_percent}%", "amount": da},
        {"head": f"HRA @ {hra_pct}% (Class {employee.city_class})", "amount": hra},
        {"head": "Transport Allowance (double — divyang)" if employee.divyang else "Transport Allowance", "amount": ta},
    ]
    gross = sum(e["amount"] for e in earnings)

    nps = round((basic + da) * rate_book.nps_employee / 100) if employee.pension_scheme == "NPS" else 0
    nps_employer = round((basic + da) * rate_book.nps_employer / 100) if employee.pension_scheme == "NPS" else 0
    gpf = employee.gpf_subscription if employee.pension_scheme == "GPF" else 0
    chss = chss_rate(employee.level, rate_book)
    group = group_of(employee.level)
    gslis = rate_book.gslis[group]
    frs = rate_book.frs[group]
    ptax = rate_book.professional_tax

    annual_gross = gross * 12
    chapter_via = 150_000 if employee.tax_regime == "old" else 0
    exemptions = hra * 12 * 0.6 if employee.tax_regime == "old" else 0
    tax_calc = compute_tax(annual_gross, employee.tax_regime, chapter_via, exemptions)
    itds = round(tax_calc["total"] / 12)

    deductions = []
    if nps:
        deductions.append({"head": "NPS — employee contribution", "amount": nps})
    if gpf:
        deductions.append({"head": "GPF subscription", "amount": gpf})
    deductions += [
        {"head": "CHSS", "amount": chss},
        {"head": "GSLIS", "amount": gslis},
        {"head": "FRS", "amount": frs},
        {"head": "Professional Tax", "amount": ptax},
        {"head": "Income Tax (TDS)", "amount": itds},
    ]
    if advance_emi_total:
        deductions.append({"head": "Advance recovery", "amount": advance_emi_total})
    total_deductions = sum(d["amount"] for d in deductions)

    return {
        "basic": basic,
        "basic_full": basic_full,
        "da": da,
        "hra": hra,
        "ta": ta,
        "gross": gross,
        "earnings": earnings,
        "deductions": deductions,
        "total_deductions": total_deductions,
        "net": gross - total_deductions,
        "nps": nps,
        "nps_employer": nps_employer,
        "gpf": gpf,
        "itds": itds,
        "annual_gross": annual_gross,
        "taxable": tax_calc["taxable"],
        "tax": tax_calc["tax"],
        "cess": tax_calc["cess"],
        "tax_total": tax_calc["total"],
        "lwp_days": lwp_days,
    }
