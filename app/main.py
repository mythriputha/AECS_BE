from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routers import advances, auth, contract_teachers, dashboard, employees, pay_matrix, payroll_runs, rates, tax, users

app = FastAPI(title="AECS VII CPC Payroll API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(employees.router)
app.include_router(pay_matrix.router)
app.include_router(rates.router)
app.include_router(advances.router)
app.include_router(contract_teachers.router)
app.include_router(tax.router)
app.include_router(dashboard.router)
app.include_router(payroll_runs.router)
app.include_router(users.router)


@app.get("/api/health")
def health():
    return {"status": "ok"}
