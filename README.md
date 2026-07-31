# AECS VII CPC Payroll — backend

FastAPI service backing `AECS_FE`: pay matrix, versioned rate book,
employees, advances, contract teachers, payroll runs (with per-run
leave and persisted payslips), tax projection, dashboard summary, and
JWT auth.

Runs against the shared `AECS` MySQL database. `employees`,
`rate_books`, `pay_level_entries`, `payroll_runs`, `payroll_run_leave`
and `payslips` are an existing schema this backend was adapted to fit
column-for-column — `advances`, `contract_teachers` and `users` are
the only tables this repo adds.

## Setup

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env   # then fill in DATABASE_URL
```

```
alembic upgrade head     # creates advances / contract_teachers / users only
python scripts/seed.py   # sample advances, contract teachers, and login users
```

## Run

```
uvicorn app.main:app --reload --port 8000
```

Docs at `http://localhost:8000/docs`. Every endpoint except
`/api/auth/login` and `/api/health` requires a bearer token.

Default seeded logins (change in production): `principal`,
`headclerk`, `accountant`, `udc`, `vendor` — all with password
`ChangeMe@123`.

```
POST /api/auth/login   (form: username, password) -> access_token
GET  /api/auth/me       (bearer token)             -> current user
```

## Rate book versioning

Rates aren't edited in place — `POST /api/rates` adds a new version
effective from a given date; `GET /api/rates/current` returns whichever
version is currently in force. Historic payroll runs keep the rate
book that was current when they ran (`payroll_runs.rate_book_id`).

## Payroll run lifecycle

```
POST /api/payroll-runs?period=2026-08        create a run (leave_import)
PUT  /api/payroll-runs/{id}/leave            set per-employee LWP days
POST /api/payroll-runs/{id}/compute          persist payslips for every employee
GET  /api/payroll-runs/{id}/payslips         read them back
PUT  /api/payroll-runs/{id}/advance          move to the next stage
```

`GET /api/employees/{id}/payslip?lwp_days=0` is a separate, unpersisted
preview computed from the current rate book — used for the employee
drawer / self-service screen without needing a run.

## Layout

- `app/models.py` — SQLAlchemy tables (schema notes on which are pre-existing vs. added)
- `app/payroll_engine.py` — pay matrix, allowances, tax slabs (ported from the FE)
- `app/auth.py` — password hashing, JWT issue/verify, `get_current_user`
- `app/routers/` — one file per resource
- `alembic/` — schema migrations
- `scripts/seed.py` — additive sample data only
