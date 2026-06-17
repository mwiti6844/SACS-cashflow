"""Report entry, finalize, and download.

Per plan open-question 2: the entry form shows a single "Finalize & Generate PDF"
button. Submitting it creates the draft and finalizes it in one server-side
sequence. Both endpoints from backend.md still exist — POST .../reports creates +
finalizes, and POST /reports/{id}/finalize can finalize an existing draft — but the
UI never leaves a draft un-finalized.
"""
from __future__ import annotations

from datetime import UTC, date, datetime
from pathlib import Path

from fastapi import APIRouter, Depends, Request
from fastapi.responses import FileResponse, RedirectResponse
from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.calculations import excess_cents
from app.db import get_db
from app.deps import require_session
from app.models import Client, Report, User
from app.money import MoneyParseError, dollars_to_cents
from app.pdf.render import render_report_pdf
from app.schemas import ReportCreate
from app.templating import templates

router = APIRouter()


def _last_finalized_report(client: Client) -> Report | None:
    finalized = [r for r in client.reports if r.status == "finalized"]
    if not finalized:
        return None
    return max(finalized, key=lambda r: r.id)


def _finalize(db: Session, client: Client, report: Report) -> None:
    """Compute totals, render the PDF once, and lock the report (flow.md)."""
    if report.status == "finalized":
        return  # Never regenerate a finalized report.
    excess = excess_cents(client.monthly_salary_cents, client.expense_budget_cents)
    report.report_date = date.today()  # Locks in at finalize (plan open-question 1).
    report.pdf_path = render_report_pdf(client, report, excess)
    report.finalized_at = datetime.now(UTC)
    report.status = "finalized"
    db.commit()


@router.get("/clients/{client_id}/reports/new")
def new_report_form(
    client_id: int,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_session),
):
    client = db.get(Client, client_id)
    if client is None:
        return RedirectResponse(url="/clients", status_code=303)

    last = _last_finalized_report(client)
    excess = excess_cents(client.monthly_salary_cents, client.expense_budget_cents)
    return templates.TemplateResponse(
        "report_entry.html",
        {
            "request": request,
            "client": client,
            "excess_cents": excess,
            # Suggested defaults, not committed values (flow.md).
            "suggested_reserve_cents": last.private_reserve_balance_cents if last else None,
            "suggested_investment_cents": last.investment_balance_cents if last else None,
            "error": None,
        },
    )


@router.post("/clients/{client_id}/reports")
async def create_report(
    client_id: int,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(require_session),
):
    client = db.get(Client, client_id)
    if client is None:
        return RedirectResponse(url="/clients", status_code=303)

    form = dict(await request.form())
    try:
        payload = ReportCreate(
            private_reserve_balance_cents=dollars_to_cents(
                form.get("private_reserve_balance", "")
            ),
            investment_balance_cents=dollars_to_cents(
                form.get("investment_balance", "")
            ),
        )
    except (MoneyParseError, ValueError, ValidationError) as exc:
        last = _last_finalized_report(client)
        excess = excess_cents(client.monthly_salary_cents, client.expense_budget_cents)
        return templates.TemplateResponse(
            "report_entry.html",
            {
                "request": request,
                "client": client,
                "excess_cents": excess,
                "suggested_reserve_cents": last.private_reserve_balance_cents if last else None,
                "suggested_investment_cents": last.investment_balance_cents if last else None,
                "error": str(exc),
            },
            status_code=400,
        )

    report = Report(
        client_id=client.id,
        status="draft",
        private_reserve_balance_cents=payload.private_reserve_balance_cents,
        investment_balance_cents=payload.investment_balance_cents,
    )
    db.add(report)
    db.commit()
    db.refresh(report)

    # Single-button flow: finalize immediately.
    _finalize(db, client, report)
    return RedirectResponse(url=f"/clients/{client.id}", status_code=303)


@router.post("/reports/{report_id}/finalize")
def finalize_report(
    report_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_session),
):
    report = db.get(Report, report_id)
    if report is None:
        return RedirectResponse(url="/clients", status_code=303)
    client = db.get(Client, report.client_id)
    _finalize(db, client, report)
    return RedirectResponse(url=f"/clients/{report.client_id}", status_code=303)


@router.get("/reports/{report_id}/pdf")
def download_pdf(
    report_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(require_session),
):
    report = db.get(Report, report_id)
    if report is None or not report.pdf_path or not Path(report.pdf_path).exists():
        return RedirectResponse(url="/clients", status_code=303)
    return FileResponse(
        report.pdf_path,
        media_type="application/pdf",
        filename=f"sacs_report_{report.id}.pdf",
    )


@router.get("/clients/{client_id}/reports")
def report_history(
    client_id: int,
    user: User = Depends(require_session),
):
    # History is shown on the client detail page; redirect there.
    return RedirectResponse(url=f"/clients/{client_id}", status_code=303)
