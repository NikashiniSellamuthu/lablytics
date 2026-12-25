"""Unit tests for reference-range evaluation using ONLY report-printed ranges."""
from app.core.constants import MSG_REF_RANGE_NOT_PROVIDED, RangeStatus
from app.services.reference_range import evaluate_against_printed_range


def test_within_printed_range():
    ev = evaluate_against_printed_range(13.5, 12.0, 16.0)
    assert ev.status == RangeStatus.WITHIN_RANGE.value
    assert "printed on your report" in ev.message


def test_outside_high_and_low():
    low_ev = evaluate_against_printed_range(10.5, 12.0, 16.0)
    assert low_ev.status == RangeStatus.OUTSIDE_LOW.value
    assert "outside the reference range printed on your report" in low_ev.message

    high_ev = evaluate_against_printed_range(17.5, 12.0, 16.0)
    assert high_ev.status == RangeStatus.OUTSIDE_HIGH.value


def test_missing_reference_range_never_uses_global_default():
    ev = evaluate_against_printed_range(13.5, None, None)
    assert ev.status == RangeStatus.NO_REFERENCE_RANGE.value
    assert ev.message == MSG_REF_RANGE_NOT_PROVIDED


def test_non_numeric_value_skips_range_comparison():
    ev = evaluate_against_printed_range(None, 12.0, 16.0)
    assert ev.status == RangeStatus.NON_NUMERIC.value
