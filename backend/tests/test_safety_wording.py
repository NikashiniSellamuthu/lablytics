"""Automated safety guard asserting no forbidden diagnostic terms appear in
LABLYTICS constants, reference-range messages, or outlier labels.
"""
from app.core.constants import (
    DISCLAIMER,
    FORBIDDEN_DIAGNOSTIC_TERMS,
    MSG_DIFFERS_FROM_PREVIOUS,
    MSG_NOT_ENOUGH_OUTLIER_DATA,
    MSG_NOT_OUTLIER,
    MSG_OUTSIDE_RANGE,
    MSG_REF_RANGE_NOT_PROVIDED,
    MSG_STATISTICAL_OUTLIER,
    MSG_WITHIN_RANGE,
)


def test_allowed_messages_contain_no_forbidden_diagnostic_terms():
    texts = [
        DISCLAIMER,
        MSG_REF_RANGE_NOT_PROVIDED,
        MSG_OUTSIDE_RANGE,
        MSG_WITHIN_RANGE,
        MSG_DIFFERS_FROM_PREVIOUS,
        MSG_STATISTICAL_OUTLIER,
        MSG_NOT_OUTLIER,
        MSG_NOT_ENOUGH_OUTLIER_DATA,
    ]
    for txt in texts:
        lower = txt.lower()
        for bad in FORBIDDEN_DIAGNOSTIC_TERMS:
            assert bad not in lower, f"Forbidden term '{bad}' found in '{txt}'"
