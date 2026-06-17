"""Money parsing/formatting and the font-size tiering for currency overflow."""
import pytest

from app.money import (
    MoneyParseError,
    cents_to_input,
    currency_size_tier,
    dollars_to_cents,
    format_currency,
)


@pytest.mark.parametrize(
    "raw,cents",
    [
        ("1234", 123_400),
        ("1,234", 123_400),
        ("$1,234.56", 123_456),
        ("1234.5", 123_450),
        ("0", 0),
        (1500, 150_000),
    ],
)
def test_dollars_to_cents_valid(raw, cents):
    assert dollars_to_cents(raw) == cents


@pytest.mark.parametrize("raw", ["", "abc", "12.345", "-5", "1.2.3", None])
def test_dollars_to_cents_rejects_bad_input(raw):
    with pytest.raises(MoneyParseError):
        dollars_to_cents(raw)


def test_dollars_to_cents_rejects_float():
    # Floats are banned to avoid representation drift.
    with pytest.raises(MoneyParseError):
        dollars_to_cents(12.34)


def test_format_currency_whole_dollars_and_suffix():
    assert format_currency(1_500_000, suffix="/mo") == "$15,000/mo"
    assert format_currency(7_500_000) == "$75,000"
    assert format_currency(None) == "—"


def test_cents_to_input_roundtrips_through_parser():
    assert cents_to_input(123_456) == "1234.56"
    assert dollars_to_cents(cents_to_input(123_456)) == 123_456


def test_size_tier_drops_as_string_grows():
    assert currency_size_tier("$15,000/mo") == "size-lg"
    assert currency_size_tier("$150,000/mo") == "size-md"
    assert currency_size_tier("$1,250,000,000/mo") == "size-sm"
