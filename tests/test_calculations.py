"""Calculation logic — the formulas are exact (CLAUDE.md), so test both branches."""
from app.calculations import excess_cents, private_reserve_target_cents


def test_excess_is_inflow_minus_outflow():
    assert excess_cents(1_500_000, 1_100_000) == 400_000


def test_excess_can_be_negative():
    assert excess_cents(1_000_000, 1_200_000) == -200_000


def test_target_uses_formula_when_no_override():
    # 6 * 1,100,000 + 250,000 = 6,850,000
    assert private_reserve_target_cents(1_100_000, 250_000) == 6_850_000


def test_target_zero_deductible_default():
    assert private_reserve_target_cents(1_100_000, 0) == 6_600_000


def test_target_override_takes_precedence():
    assert (
        private_reserve_target_cents(1_100_000, 250_000, override_cents=9_000_000)
        == 9_000_000
    )


def test_target_override_zero_is_honored_not_treated_as_unset():
    # override of 0 is a real value (not None), so it must win over the formula.
    assert private_reserve_target_cents(1_100_000, 250_000, override_cents=0) == 0
