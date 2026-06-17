"""Render the SACS report HTML to a PDF on disk via WeasyPrint.

The rendered file is the permanent record (flow.md): written once at finalize and
never regenerated. The filename embeds the report id so paths are stable and unique.
"""
from __future__ import annotations

from datetime import date
from pathlib import Path

from app.config import PDF_DIR
from app.models import Client, Report
from app.templating import templates


def _context(client: Client, report: Report, excess_cents: int) -> dict:
    """Everything the SACS template needs, as plain values (no ORM access in template)."""
    return {
        "household_name": client.household_name,
        "client1_name": client.client1_name,
        "client2_name": client.client2_name,
        "client1_salary_cents": client.client1_salary_cents,
        "client2_salary_cents": client.client2_salary_cents,
        "report_date": (report.report_date or date.today()).isoformat(),
        "monthly_salary_cents": client.monthly_salary_cents,  # Inflow total (sum)
        "expense_budget_cents": client.expense_budget_cents,
        "excess_cents": excess_cents,
        "private_reserve_balance_cents": report.private_reserve_balance_cents,
        "investment_balance_cents": report.investment_balance_cents,
        # Static labels, never computed (backend.md / real template wording).
        "floor_label": "$1,000 Floor",
        "fica_caption": "6X Monthly Expenses + Deductibles",
        "investment_caption": "Remainder",
    }


def render_report_pdf(client: Client, report: Report, excess_cents: int) -> str:
    """Render and write the PDF; return its filesystem path as a string."""
    from weasyprint import HTML

    PDF_DIR.mkdir(parents=True, exist_ok=True)
    context = _context(client, report, excess_cents)

    # Render the template to an HTML string, then convert. request=None is fine
    # because the SACS template never calls url_for/request-bound helpers.
    html = templates.get_template("sacs_pdf.html").render(**context)

    out_path = Path(PDF_DIR) / f"sacs_report_{report.id}.pdf"
    HTML(string=html).write_pdf(str(out_path))
    return str(out_path)
