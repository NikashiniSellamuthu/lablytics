"""Unit tests for trends, unit mismatch handling, and missing-data gap preservation."""
from datetime import date

from app.core.constants import (
    MSG_UNIT_MISMATCH,
    MSG_UPLOAD_ANOTHER_FOR_TRENDS,
    TrendDirection,
    UploadStatus,
)
from app.db.models import ReportResult, Upload
from app.services.trends import compute_trend_for_test


def _add_verified_report(db, user_id, rpt_date: date, rows: list[tuple]):
    u = Upload(
        user_id=user_id,
        original_filename=f"syn_{rpt_date}.pdf",
        encrypted_path="dummy/path.enc",
        mime_type="application/pdf",
        file_extension="pdf",
        file_size_bytes=1234,
        page_count=1,
        status=UploadStatus.VERIFIED.value,
        report_date=rpt_date,
        report_type_detected="CBC",
    )
    db.add(u)
    db.flush()
    for cname, val, unit, low, high in rows:
        db.add(
            ReportResult(
                upload_id=u.id,
                canonical_name=cname,
                raw_test_name=cname,
                value_text=str(val),
                value_numeric_enc=str(val),
                unit=unit,
                reference_low_enc=str(low) if low is not None else None,
                reference_high_enc=str(high) if high is not None else None,
                reference_text=f"{low} - {high}" if (low is not None and high is not None) else None,
                confidence=1.0,
                status="OK",
                is_verified=True,
            )
        )
    db.commit()
    return u


def test_single_report_prompts_to_upload_another(db_session, seeded_users):
    u = seeded_users["user1"]
    _add_verified_report(db_session, u.id, date(2026, 1, 1), [("hemoglobin", 13.5, "g/dL", 12.0, 16.0)])
    trend = compute_trend_for_test(db_session, u.id, "hemoglobin")
    assert trend.has_enough_for_trend is False
    assert trend.change_message == MSG_UPLOAD_ANOTHER_FOR_TRENDS
    assert len(trend.points) == 1


def test_missing_test_leaves_explicit_gap_never_interpolated(db_session, seeded_users):
    u = seeded_users["user1"]
    _add_verified_report(db_session, u.id, date(2026, 1, 1), [("hemoglobin", 12.5, "g/dL", 12.0, 16.0)])
    # Second report omits hemoglobin entirely
    _add_verified_report(db_session, u.id, date(2026, 2, 1), [("platelet_count", 250000, "/uL", 150000, 450000)])
    _add_verified_report(db_session, u.id, date(2026, 3, 1), [("hemoglobin", 14.5, "g/dL", 12.0, 16.0)])

    trend = compute_trend_for_test(db_session, u.id, "hemoglobin")
    assert trend.has_enough_for_trend is True
    assert len(trend.points) == 3
    assert trend.points[1].value is None
    assert trend.points[1].range_status == "MISSING_IN_REPORT"
    assert trend.trend_direction == TrendDirection.INCREASED.value


def test_unit_conversion_and_incompatible_unit_mismatch(db_session, seeded_users):
    u = seeded_users["user1"]
    _add_verified_report(db_session, u.id, date(2026, 1, 1), [("hemoglobin", 130.0, "g/L", 120.0, 160.0)])
    _add_verified_report(db_session, u.id, date(2026, 2, 1), [("hemoglobin", 13.2, "g/dL", 12.0, 16.0)])

    trend = compute_trend_for_test(db_session, u.id, "hemoglobin")
    assert trend.unit_mismatch_detected is False
    assert trend.points[0].converted is True
    assert trend.points[0].value == 13.0
    assert trend.trend_direction == TrendDirection.STABLE.value

    # Add incompatible unit to confirm UNIT_MISMATCH flagging
    _add_verified_report(db_session, u.id, date(2026, 3, 1), [("hemoglobin", 9.9, "bogus_unit", 1.0, 20.0)])
    trend2 = compute_trend_for_test(db_session, u.id, "hemoglobin")
    assert trend2.unit_mismatch_detected is True
    assert trend2.unit_mismatch_message == MSG_UNIT_MISMATCH
