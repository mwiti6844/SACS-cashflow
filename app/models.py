"""ORM models mapped exactly to the schema in backend.md.

All money is integer cents (CLAUDE.md non-negotiable: never float for currency).
"""
from datetime import date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String, nullable=False)
    email: Mapped[str] = mapped_column(String, nullable=False, unique=True)
    password_hash: Mapped[str] = mapped_column(String, nullable=False)


class Client(Base):
    __tablename__ = "clients"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    household_name: Mapped[str] = mapped_column(String, nullable=False)

    client1_name: Mapped[str] = mapped_column(String, nullable=False)
    client1_dob: Mapped[date | None] = mapped_column(Date, nullable=True)
    client1_ssn_last4: Mapped[str | None] = mapped_column(String, nullable=True)

    client2_name: Mapped[str | None] = mapped_column(String, nullable=True)
    client2_dob: Mapped[date | None] = mapped_column(Date, nullable=True)
    client2_ssn_last4: Mapped[str | None] = mapped_column(String, nullable=True)

    # Inflow is split per client to match the real SACS template ("$8,000 - Client 1",
    # "$7,000 - Client 2"). monthly_salary_cents (below) is their sum and is what the
    # excess formula consumes (CLAUDE.md), so that rule is unchanged.
    client1_salary_cents: Mapped[int] = mapped_column(Integer, nullable=False)
    client2_salary_cents: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    expense_budget_cents: Mapped[int] = mapped_column(Integer, nullable=False)
    insurance_deductible_total_cents: Mapped[int] = mapped_column(
        Integer, nullable=False, default=0
    )
    # Dormant this slice: nullable and unused, no UI. calculations.py falls back to
    # the formula when null (see plan open-question 3).
    private_reserve_target_override_cents: Mapped[int | None] = mapped_column(
        Integer, nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )

    reports: Mapped[list["Report"]] = relationship(
        back_populates="client", order_by="Report.id"
    )

    @property
    def monthly_salary_cents(self) -> int:
        """Total monthly inflow = both clients' salaries. The excess formula and the
        SACS Inflow figure both read this; the per-client split feeds the diagram."""
        return self.client1_salary_cents + (self.client2_salary_cents or 0)


class Report(Base):
    __tablename__ = "reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    client_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("clients.id"), nullable=False
    )
    # Nullable until finalize: report_date is set when the report locks in
    # (plan open-question 1), a deliberate deviation from the literal NOT NULL.
    report_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    status: Mapped[str] = mapped_column(String, nullable=False, default="draft")

    private_reserve_balance_cents: Mapped[int | None] = mapped_column(
        Integer, nullable=True
    )
    investment_balance_cents: Mapped[int | None] = mapped_column(Integer, nullable=True)

    pdf_path: Mapped[str | None] = mapped_column(String, nullable=True)
    finalized_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    client: Mapped["Client"] = relationship(back_populates="reports")
