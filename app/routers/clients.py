"""Client CRUD — create, list, detail, edit. All routes session-gated."""
from __future__ import annotations

from datetime import UTC, date, datetime

from fastapi import APIRouter, Depends, Request
from fastapi.responses import RedirectResponse
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.calculations import excess_cents, private_reserve_target_cents
from app.db import get_db
from app.deps import require_session
from app.models import Client, User
from app.money import MoneyParseError, cents_to_input, dollars_to_cents
from app.schemas import ClientCreate, ClientUpdate
from app.templating import templates

router = APIRouter()

# Form field names (the editable dollar fields, not the *_cents storage names).
_EMPTY_FORM = {
    "household_name": "",
    "client1_name": "",
    "client1_dob": "",
    "client1_ssn_last4": "",
    "client1_salary": "",
    "client2_name": "",
    "client2_dob": "",
    "client2_ssn_last4": "",
    "client2_salary": "",
    "expense_budget": "",
    "insurance_deductible_total": "",
}


def _values_from_client(client: Client) -> dict:
    """Map a stored client to form-field string values for the edit form."""
    return {
        "household_name": client.household_name,
        "client1_name": client.client1_name,
        "client1_dob": client.client1_dob.isoformat() if client.client1_dob else "",
        "client1_ssn_last4": client.client1_ssn_last4 or "",
        "client2_name": client.client2_name or "",
        "client2_dob": client.client2_dob.isoformat() if client.client2_dob else "",
        "client2_ssn_last4": client.client2_ssn_last4 or "",
        "client1_salary": cents_to_input(client.client1_salary_cents),
        "client2_salary": cents_to_input(client.client2_salary_cents),
        "expense_budget": cents_to_input(client.expense_budget_cents),
        "insurance_deductible_total": cents_to_input(
            client.insurance_deductible_total_cents
        ),
    }


def _values_from_form(form: dict) -> dict:
    """Re-render values after a validation error: keep what the user typed."""
    return {key: (form.get(key) or "") for key in _EMPTY_FORM}


def _parse_dob(raw: str | None) -> date | None:
    raw = (raw or "").strip()
    if raw == "":
        return None
    return date.fromisoformat(raw)  # raises ValueError on bad input


def _form_to_payload(form: dict[str, str]) -> dict:
    """Convert raw form strings into a dict ready for ClientCreate/Update.

    Money fields go through dollars_to_cents; dates through ISO parsing. Raises
    MoneyParseError or ValueError on bad input, caught by the caller.
    """
    return {
        "household_name": form.get("household_name", "").strip(),
        "client1_name": form.get("client1_name", "").strip(),
        "client1_dob": _parse_dob(form.get("client1_dob")),
        "client1_ssn_last4": (form.get("client1_ssn_last4") or "").strip() or None,
        "client2_name": (form.get("client2_name") or "").strip() or None,
        "client2_dob": _parse_dob(form.get("client2_dob")),
        "client2_ssn_last4": (form.get("client2_ssn_last4") or "").strip() or None,
        "client1_salary_cents": dollars_to_cents(form.get("client1_salary", "")),
        "client2_salary_cents": dollars_to_cents(form.get("client2_salary") or "0"),
        "expense_budget_cents": dollars_to_cents(form.get("expense_budget", "")),
        "insurance_deductible_total_cents": dollars_to_cents(
            form.get("insurance_deductible_total") or "0"
        ),
    }


def _last_report_date(client: Client) -> date | None:
    finalized = [r for r in client.reports if r.report_date is not None]
    if not finalized:
        return None
    return max(r.report_date for r in finalized)


@router.get("/clients")
def list_clients(
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_session),
):
    clients = db.query(Client).order_by(Client.household_name).all()
    rows = [{"client": c, "last_report_date": _last_report_date(c)} for c in clients]
    return templates.TemplateResponse(
        "clients_list.html", {"request": request, "rows": rows}
    )


@router.get("/clients/new")
def new_client_form(
    request: Request, user: User = Depends(require_session)
):
    return templates.TemplateResponse(
        "client_form.html",
        {
            "request": request,
            "values": dict(_EMPTY_FORM),
            "error": None,
            "action": "/clients",
            "title": "Add client",
        },
    )


@router.post("/clients")
async def create_client(
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_session),
):
    form = dict(await request.form())
    try:
        payload = ClientCreate(**_form_to_payload(form))
    except (MoneyParseError, ValueError, ValidationError) as exc:
        return templates.TemplateResponse(
            "client_form.html",
            {
                "request": request,
                "values": _values_from_form(form),
                "error": str(exc),
                "action": "/clients",
                "title": "Add client",
            },
            status_code=400,
        )
    client = Client(**payload.model_dump())
    db.add(client)
    db.commit()
    db.refresh(client)
    return RedirectResponse(url=f"/clients/{client.id}", status_code=303)


@router.get("/clients/{client_id}")
def client_detail(
    client_id: int,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_session),
):
    client = db.get(Client, client_id)
    if client is None:
        return RedirectResponse(url="/clients", status_code=303)
    excess = excess_cents(client.monthly_salary_cents, client.expense_budget_cents)
    target = private_reserve_target_cents(
        client.expense_budget_cents,
        client.insurance_deductible_total_cents,
        client.private_reserve_target_override_cents,
    )
    history = sorted(client.reports, key=lambda r: r.id, reverse=True)
    return templates.TemplateResponse(
        "client_detail.html",
        {
            "request": request,
            "client": client,
            "excess_cents": excess,
            "target_cents": target,
            "history": history,
        },
    )


@router.get("/clients/{client_id}/edit")
def edit_client_form(
    client_id: int,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_session),
):
    client = db.get(Client, client_id)
    if client is None:
        return RedirectResponse(url="/clients", status_code=303)
    return templates.TemplateResponse(
        "client_form.html",
        {
            "request": request,
            "values": _values_from_client(client),
            "error": None,
            "action": f"/clients/{client_id}",
            "title": f"Edit {client.household_name}",
        },
    )


@router.post("/clients/{client_id}")
async def update_client(
    client_id: int,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_session),
):
    """Edit via POST. HTML forms can't issue PUT natively, and this slice keeps JS
    to a minimum, so the edit endpoint is POST (plan open-question 5)."""
    client = db.get(Client, client_id)
    if client is None:
        return RedirectResponse(url="/clients", status_code=303)
    form = dict(await request.form())
    try:
        payload = ClientUpdate(**_form_to_payload(form))
    except (MoneyParseError, ValueError, ValidationError) as exc:
        return templates.TemplateResponse(
            "client_form.html",
            {
                "request": request,
                "values": _values_from_form(form),
                "error": str(exc),
                "action": f"/clients/{client_id}",
                "title": f"Edit {client.household_name}",
            },
            status_code=400,
        )
    # Standard ORM load → set → commit (see plan note on immutability scope).
    for field, value in payload.model_dump().items():
        setattr(client, field, value)
    client.updated_at = datetime.now(UTC)
    db.commit()
    return RedirectResponse(url=f"/clients/{client_id}", status_code=303)
