"""Reference range evaluation using ONLY the range printed on the uploaded report.

Medical-adjacent safety rules:
- NEVER apply a global or age/sex-computed default reference range.
- If a report does not provide a reference range for a test, return
  NO_REFERENCE_RANGE with the message: "Reference range not provided on this report".
- Never produce disease names or clinical interpretations.
"""
from dataclasses import dataclass
from typing import Optional

from app.core.constants import (
    MSG_OUTSIDE_RANGE,
    MSG_REF_RANGE_NOT_PROVIDED,
    MSG_WITHIN_RANGE,
    RangeStatus,
)


@dataclass(frozen=True)
class RangeEvaluation:
    status: str
    message: str


def evaluate_against_printed_range(
    value_numeric: Optional[float],
    reference_low: Optional[float],
    reference_high: Optional[float],
) -> RangeEvaluation:
    """Compare a numeric value strictly against the report's own printed bounds."""
    if value_numeric is None:
        return RangeEvaluation(
            status=RangeStatus.NON_NUMERIC.value,
            message="Value is non-numeric or missing; range comparison not performed.",
        )

    if reference_low is None and reference_high is None:
        return RangeEvaluation(
            status=RangeStatus.NO_REFERENCE_RANGE.value,
            message=MSG_REF_RANGE_NOT_PROVIDED,
        )

    if reference_low is not None and value_numeric < reference_low:
        return RangeEvaluation(
            status=RangeStatus.OUTSIDE_LOW.value,
            message=f"Below lower bound — {MSG_OUTSIDE_RANGE}.",
        )

    if reference_high is not None and value_numeric > reference_high:
        return RangeEvaluation(
            status=RangeStatus.OUTSIDE_HIGH.value,
            message=f"Above upper bound — {MSG_OUTSIDE_RANGE}.",
        )

    return RangeEvaluation(
        status=RangeStatus.WITHIN_RANGE.value,
        message=f"{MSG_WITHIN_RANGE.capitalize()}.",
    )
