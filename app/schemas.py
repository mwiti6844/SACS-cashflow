"""Pydantic models — required-field and integer-cents enforcement at the boundary.

This is techstack.md's stated reason for choosing FastAPI: make it impossible to
persist a client or a report with missing or wrongly-typed data. HTML form strings
are converted to cents in the router (via money.dollars_to_cents) before building
these models, so by the time data reaches here, money is already integer cents.
"""
from __future__ import annotations

from datetime import date

from pydantic import BaseModel, Field, field_validator


class ClientBase(BaseModel):
    household_name: str = Field(min_length=1)
    client1_name: str = Field(min_length=1)
    client1_dob: date | None = None
    client1_ssn_last4: str | None = None
    client2_name: str | None = None
    client2_dob: date | None = None
    client2_ssn_last4: str | None = None
    client1_salary_cents: int = Field(ge=0)
    client2_salary_cents: int = Field(ge=0, default=0)
    expense_budget_cents: int = Field(ge=0)
    insurance_deductible_total_cents: int = Field(ge=0, default=0)

    @field_validator("client1_ssn_last4", "client2_ssn_last4")
    @classmethod
    def _ssn_last4(cls, v: str | None) -> str | None:
        if v is None or v == "":
            return None
        if not (v.isdigit() and len(v) == 4):
            raise ValueError("SSN last-4 must be exactly 4 digits")
        return v

    @field_validator("client2_name")
    @classmethod
    def _blank_to_none(cls, v: str | None) -> str | None:
        return v or None


class ClientCreate(ClientBase):
    pass


class ClientUpdate(ClientBase):
    pass


class ReportCreate(BaseModel):
    """Both balances required — the form can't submit without them (frontend.md)."""

    private_reserve_balance_cents: int = Field(ge=0)
    investment_balance_cents: int = Field(ge=0)
