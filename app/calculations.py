"""SACS calculations — exact, from the client transcript (backend.md / CLAUDE.md).

Pure functions over integer cents. Nothing is subtracted beyond what these formulas
state (CLAUDE.md non-negotiable). No float anywhere.
"""
from __future__ import annotations


def excess_cents(monthly_salary_cents: int, expense_budget_cents: int) -> int:
    """Inflow minus outflow."""
    return monthly_salary_cents - expense_budget_cents


def private_reserve_target_cents(
    expense_budget_cents: int,
    insurance_deductible_total_cents: int,
    override_cents: int | None = None,
) -> int:
    """Six months of expenses plus insurance deductibles, unless overridden.

    `override_cents` is dormant this slice (no UI sets it), but the fallback is
    honored if it is ever populated.
    """
    if override_cents is not None:
        return override_cents
    return 6 * expense_budget_cents + insurance_deductible_total_cents
