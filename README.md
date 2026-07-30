# AECS VII CPC Payroll — backend

FastAPI service mirroring the pay-computation logic in `AECS_FE`
(`aecs-payroll-app.jsx`): pay matrix, rate book, employees, advances,
contract teachers, tax projection, dashboard summary.

## Setup

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

`.env` defaults to a local SQLite file (`aecs_payroll.db`) so the API
runs with no server to stand up. Point `DATABASE_URL` at your real
database when it's ready — see below.

## Create the database and tables

Once you have a real server, create an empty database on it first
(Alembic only creates tables, not the database itself):

```sql
-- PostgreSQL
CREATE DATABASE aecs_payroll;

-- MySQL
CREATE DATABASE aecs_payroll CHARACTER SET utf8mb4;

-- SQL Server
CREATE DATABASE aecs_payroll;
```

Then update `DATABASE_URL` in `.env` (see `.env.example` for the URL
format per engine), install the matching driver from
`requirements.txt`, and run:

```
alembic upgrade head
python scripts/seed.py   # rate book, pay levels, a few sample records
```

## Run

```
uvicorn app.main:app --reload --port 8000
```

Docs at `http://localhost:8000/docs`.

## Layout

- `app/models.py` — SQLAlchemy tables
- `app/payroll_engine.py` — pay matrix, allowances, tax slabs (ported from the FE)
- `app/routers/` — one file per resource
- `alembic/` — schema migrations
- `scripts/seed.py` — rate book + pay-level defaults + sample data
