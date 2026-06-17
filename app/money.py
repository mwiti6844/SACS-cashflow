"""Currency helpers — integer cents in, formatted strings out.

CLAUDE.md non-negotiable: money is integer cents everywhere; never float. Parsing
accepts a human dollar string and returns cents; formatting goes the other way for
display and the PDF.
"""
from __future__ import annotations

import re

# Strings strictly longer than these thresholds drop to the next size tier so a
# long figure never overflows a fixed-width bubble (techstack.md known risk).
# We size by display length, never by truncating the number itself.
_SIZE_TIERS: tuple[tuple[int, str], ...] = (
    (10, "size-lg"),  # up to "$99,999/mo" (10 chars)
    (13, "size-md"),  # up to "$9,999,999/mo" (13 chars)
    (10_000, "size-sm"),  # everything longer
)


class MoneyParseError(ValueError):
    """Raised when a dollar input cannot be parsed into integer cents."""


def dollars_to_cents(raw: str | int | float) -> int:
    """Convert a user-entered dollar amount to integer cents.

    Accepts "$1,234.56", "1234.56", "1234", or an int. Rejects anything that is
    not a clean non-negative money value. Never returns a float.
    """
    if isinstance(raw, bool):  # bool is an int subclass; reject explicitly.
        raise MoneyParseError("Boolean is not a valid money value")
    if isinstance(raw, int):
        if raw < 0:
            raise MoneyParseError("Money value cannot be negative")
        return raw * 100
    if isinstance(raw, float):
        # Disallow float to avoid representation drift; force string discipline.
        raise MoneyParseError("Provide money as a string, not a float")

    if raw is None:
        raise MoneyParseError("Money value is required")

    cleaned = raw.strip().replace(",", "").replace("$", "")
    if cleaned == "":
        raise MoneyParseError("Money value is required")
    if not re.fullmatch(r"\d+(\.\d{1,2})?", cleaned):
        raise MoneyParseError(f"Invalid money value: {raw!r}")

    if "." in cleaned:
        whole, frac = cleaned.split(".")
        frac = (frac + "00")[:2]  # pad "5" -> "50"
    else:
        whole, frac = cleaned, "00"
    return int(whole) * 100 + int(frac)


def format_currency(cents: int | None, *, suffix: str = "") -> str:
    """Format integer cents as "$X,XXX" (whole dollars), optional suffix like "/mo".

    Whole-dollar display matches the SACS template ("$15,000/mo"); cents are
    rounded to the nearest dollar only for display, never in stored data.
    """
    if cents is None:
        return "—"
    dollars = round(cents / 100)
    return f"${dollars:,}{suffix}"


def cents_to_input(cents: int | None) -> str:
    """Plain decimal string for an HTML input value, e.g. 123456 -> "1234.56".

    No "$" or thousands separators — this is the editable round-trip form of a
    stored cents value, parseable back by dollars_to_cents.
    """
    if cents is None:
        return ""
    return f"{cents // 100}.{cents % 100:02d}"


def currency_size_tier(formatted: str) -> str:
    """Return the CSS size class for a formatted currency string by its length."""
    length = len(formatted)
    for max_len, cls in _SIZE_TIERS:
        if length <= max_len:
            return cls
    return _SIZE_TIERS[-1][1]
