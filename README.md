# SACS Portal

A small internal web app for a financial-planning team to generate **SACS
(Simple Automated Cashflow System)** reports for client households. It replaces a
manual, hours-long process of pulling balances and hand-computing cash-flow math
with a guided data-entry form and a one-click, position-stable PDF.

Built with **FastAPI · SQLite · SQLAlchemy · Jinja2 · WeasyPrint** — three
server-rendered HTML screens, no frontend framework.

## What it does

- **Session-gated access** — seeded team accounts; every route except `/login`
  requires a valid session.
- **Client profiles** — household with up to two clients (name/DOB/SSN last-4 and
  each person's monthly salary), expense budget, and insurance deductible total.
- **Quarterly report entry** — static fields pre-filled, two editable balance
  fields (Private Reserve, Investment), each with a "use last value" shortcut.
- **Automatic math** — `excess = total salary − expenses` and the Private Reserve
  Target, all in integer cents (never floats).
- **SACS PDF** — a two-page, fixed-layout report (Inflow / Outflow / Private
  Reserve diagram + FICA / Investment detail) rendered with WeasyPrint. Once
  finalized, the PDF is the permanent record and is never regenerated.

## Run with Docker (recommended)

WeasyPrint needs native libraries (Pango/Cairo/gdk-pixbuf); the Docker image
installs them for you.

```bash
docker compose up --build
```

Then open http://localhost:8000. The SQLite database and generated PDFs persist on
a named volume across restarts.

## Run locally (without Docker)

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

On macOS, WeasyPrint also needs native libraries:

```bash
brew install pango
```

## Logging in

Three team accounts are seeded automatically on first startup. For local testing,
use the development defaults:

| Email | Password |
|---|---|
| `andrew@windbrook.example` | `changeme-andrew` |
| `rebecca@windbrook.example` | `changeme-rebecca` |
| `maryann@windbrook.example` | `changeme-maryann` |

These are placeholders for local use only and **must be overridden via environment
variables before any real deployment** (see Configuration below). Passwords are
applied only on first startup while the user table is empty.

## Configuration (environment variables)

| Variable | Purpose | Default (dev only) |
|---|---|---|
| `SESSION_SECRET` | Session cookie signing key | insecure dev value |
| `DATABASE_URL` | SQLAlchemy DB URL | `sqlite:///./app.db` |
| `PDF_DIR` | Where finalized PDFs are written | `./generated_pdfs` |
| `SEED_PW_ANDREW` / `SEED_PW_REBECCA` / `SEED_PW_MARYANN` | Seeded account passwords | placeholder values |

Seed passwords are only applied on first startup when the user table is empty. To
re-seed with new passwords, reset the database (`docker compose down -v`).

## Tests

```bash
.venv/bin/python -m pytest -q
```

PDF-generation tests require the native WeasyPrint dependencies above; without
them, non-PDF tests still run but report finalization can't render a PDF.

## Project layout

```
app/
  main.py            FastAPI app, middleware, routers, startup
  config.py          settings & seed accounts (env-overridable)
  db.py models.py    SQLAlchemy engine and ORM (users, clients, reports)
  schemas.py         Pydantic validation at the form boundary
  security.py deps.py auth (bcrypt hashing + session gate)
  money.py           dollars↔cents, currency formatting, font tiering
  calculations.py    excess & Private Reserve Target (pure, integer cents)
  routers/           auth, clients, reports endpoints
  pdf/render.py      Jinja2 → WeasyPrint PDF
  templates/         HTML screens + sacs_pdf.html (print template)
  static/            CSS + the "use last value" script
tests/               unit + integration tests
```

## Scope

This is the V1 slice: **SACS only**. The TCC / net-worth report, Canva export,
external integrations, and granular per-person permissions are intentionally out of
scope for this version.
