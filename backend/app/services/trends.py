"""Trend calculation service.

Medical-adjacent constraints strictly enforced:
- Requires at least 2 confirmed reports with compatible units to show a trend.
- With 1 report, returns the value and "Upload another report to see trends."
- Missing values remain None (NEVER interpolated or forward-filled) -> trend line gaps.
- Change indicators use ONLY: "increased", "decreased", "stable" (threshold from config).
- Reference band comes strictly from EACH report's own printed reference range.
- Integrates per-user IsolationForest statistical outlier detection (min 5 samples).
"""
from datetime import date
from typing import Dict, List, Optional

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.constants import (
    MSG_DIFFERS_FROM_PREVIOUS,
    MSG_NOT_ENOUGH_OUTLIER_DATA,
    MSG_UNIT_MISMATCH,
    MSG_UPLOAD_ANOTHER_FOR_TRENDS,
    TrendDirection,
)
from app.db.models import CanonicalTest, ReportResult, SystemSetting, Upload
from app.schemas.trends import AvailableTestItem, TrendPoint, TrendResponse
from app.services.reference_range import evaluate_against_printed_range
from app.services.units import convert_value, load_conversion_rules, normalize_unit_symbol
from ml.outlier_detector import detect_statistical_outliers


def _get_setting_float(db: Session, key: str, default: float) -> float:
    setting = db.query(SystemSetting).filter(SystemSetting.key == key).first()
    if setting and isinstance(setting.value, (int, float)):
        return float(setting.value)
    return default


def get_available_tests_for_user(db: Session, user_id: str) -> List[AvailableTestItem]:
    """List canonical tests present in the user's confirmed reports."""
    rows = (
        db.query(ReportResult, Upload)
        .join(Upload, ReportResult.upload_id == Upload.id)
        .filter(
            Upload.user_id == user_id,
            Upload.status == "VERIFIED",
            ReportResult.is_verified.is_(True),
            ReportResult.canonical_name.isnot(None),
        )
        .order_by(Upload.report_date.desc().nullslast(), Upload.created_at.desc())
        .all()
    )

    canonical_info = {
        ct.canonical_name: ct for ct in db.query(CanonicalTest).all()
    }
    agg: Dict[str, Dict] = {}
    for res, _upload in rows:
        cname = res.canonical_name
        if not cname:
            continue
        if cname not in agg:
            ct = canonical_info.get(cname)
            agg[cname] = {
                "canonical_name": cname,
                "display_name": ct.display_name if ct else cname.replace("_", " ").title(),
                "report_type_code": ct.report_type.code if (ct and ct.report_type) else None,
                "confirmed_count": 0,
                "latest_unit": res.unit,
            }
        agg[cname]["confirmed_count"] += 1

    return [AvailableTestItem(**item) for item in sorted(agg.values(), key=lambda x: x["display_name"])]


def compute_trend_for_test(
    db: Session,
    user_id: str,
    canonical_name: str,
) -> TrendResponse:
    settings = get_settings()
    stability_pct = _get_setting_float(
        db, "trend_stability_threshold_pct", settings.TREND_STABILITY_THRESHOLD_PCT
    )
    min_outlier_samples = int(
        _get_setting_float(db, "min_outlier_samples", float(settings.MIN_OUTLIER_SAMPLES))
    )

    ct = db.query(CanonicalTest).filter(CanonicalTest.canonical_name == canonical_name).first()
    display_name = ct.display_name if ct else canonical_name.replace("_", " ").title()

    # Fetch ALL confirmed uploads for this user ordered chronologically so that
    # reports where this test is ABSENT appear explicitly as value=None gaps.
    uploads = (
        db.query(Upload)
        .filter(Upload.user_id == user_id, Upload.status == "VERIFIED")
        .order_by(Upload.report_date.asc().nullslast(), Upload.created_at.asc())
        .all()
    )

    if not uploads:
        return TrendResponse(
            canonical_name=canonical_name,
            display_name=display_name,
            comparison_unit=None,
            point_count=0,
            has_enough_for_trend=False,
            trend_direction=TrendDirection.INSUFFICIENT_DATA.value,
            percent_change=None,
            change_message=MSG_UPLOAD_ANOTHER_FOR_TRENDS,
            outlier_status="INSUFFICIENT_DATA",
            outlier_message=MSG_NOT_ENOUGH_OUTLIER_DATA,
            min_outlier_samples=min_outlier_samples,
            points=[],
        )

    # Map upload_id -> verified ReportResult for this canonical test
    upload_ids = [u.id for u in uploads]
    results = (
        db.query(ReportResult)
        .filter(
            ReportResult.upload_id.in_(upload_ids),
            ReportResult.canonical_name == canonical_name,
            ReportResult.is_verified.is_(True),
        )
        .all()
    )
    result_by_upload: Dict[str, ReportResult] = {r.upload_id: r for r in results}

    # Determine comparison unit from the most recent result that has a unit
    ordered_present = [result_by_upload[u.id] for u in uploads if u.id in result_by_upload]
    comparison_unit: Optional[str] = None
    for res in reversed(ordered_present):
        if res.unit:
            comparison_unit = res.unit
            break

    conversion_rules = load_conversion_rules()
    points: List[TrendPoint] = []
    compatible_values: List[float] = []
    compatible_point_indices: List[int] = []
    unit_mismatch_detected = False

    # Build timeline preserving explicit None gaps where the test is absent.
    first_present_idx = None
    last_present_idx = None
    for idx, upload in enumerate(uploads):
        if upload.id in result_by_upload:
            if first_present_idx is None:
                first_present_idx = idx
            last_present_idx = idx

    if first_present_idx is None:
        return TrendResponse(
            canonical_name=canonical_name,
            display_name=display_name,
            comparison_unit=None,
            point_count=0,
            has_enough_for_trend=False,
            trend_direction=TrendDirection.INSUFFICIENT_DATA.value,
            percent_change=None,
            change_message=MSG_UPLOAD_ANOTHER_FOR_TRENDS,
            outlier_status="INSUFFICIENT_DATA",
            outlier_message=MSG_NOT_ENOUGH_OUTLIER_DATA,
            min_outlier_samples=min_outlier_samples,
            points=[],
        )

    for idx in range(first_present_idx, last_present_idx + 1):
        upload = uploads[idx]
        rpt_date: date = upload.report_date or upload.created_at.date()
        res = result_by_upload.get(upload.id)

        if res is None:
            # Missing test in this report -> explicit gap (NEVER interpolate/forward-fill).
            points.append(
                TrendPoint(
                    upload_id=upload.id,
                    report_date=rpt_date,
                    value=None,
                    raw_value_text=None,
                    unit=comparison_unit,
                    original_unit=None,
                    converted=False,
                    unit_mismatch=False,
                    reference_low=None,
                    reference_high=None,
                    reference_text=None,
                    range_status="MISSING_IN_REPORT",
                    range_message="Test absent from this report.",
                )
            )
            continue

        val_num = res.value_numeric
        orig_unit = res.unit
        ref_low = res.reference_low
        ref_high = res.reference_high
        converted = False
        unit_mismatch = False
        comparable_val: Optional[float] = None
        comp_low = ref_low
        comp_high = ref_high

        if val_num is not None and comparison_unit:
            if normalize_unit_symbol(orig_unit) == normalize_unit_symbol(comparison_unit):
                comparable_val = val_num
            else:
                conv_val, was_conv, mismatch = convert_value(
                    val_num,
                    orig_unit,
                    comparison_unit,
                    canonical_name=canonical_name,
                    rules=conversion_rules,
                )
                if mismatch:
                    unit_mismatch = True
                    unit_mismatch_detected = True
                else:
                    comparable_val = conv_val
                    converted = was_conv
                    # Also convert the report's printed reference bounds into comparison_unit.
                    if ref_low is not None:
                        comp_low, _, _ = convert_value(
                            ref_low, orig_unit, comparison_unit, canonical_name, conversion_rules
                        )
                    if ref_high is not None:
                        comp_high, _, _ = convert_value(
                            ref_high, orig_unit, comparison_unit, canonical_name, conversion_rules
                        )
        elif val_num is not None:
            comparable_val = val_num

        # Evaluate strictly against the report's OWN printed reference range.
        range_eval = evaluate_against_printed_range(val_num, ref_low, ref_high)

        pt_idx = len(points)
        if comparable_val is not None and not unit_mismatch:
            compatible_values.append(comparable_val)
            compatible_point_indices.append(pt_idx)

        points.append(
            TrendPoint(
                upload_id=upload.id,
                report_date=rpt_date,
                value=None if unit_mismatch else comparable_val,
                raw_value_text=res.value_text,
                unit=comparison_unit if not unit_mismatch else orig_unit,
                original_unit=orig_unit,
                converted=converted,
                unit_mismatch=unit_mismatch,
                reference_low=comp_low if not unit_mismatch else ref_low,
                reference_high=comp_high if not unit_mismatch else ref_high,
                reference_text=res.reference_text,
                range_status=range_eval.status,
                range_message=range_eval.message,
            )
        )

    # Trend comparison requires at least 2 compatible numeric reports.
    point_count = len(compatible_values)
    has_enough_for_trend = point_count >= 2
    if not has_enough_for_trend:
        trend_direction = TrendDirection.INSUFFICIENT_DATA.value
        pct_change = None
        change_message = MSG_UPLOAD_ANOTHER_FOR_TRENDS
    else:
        prev_val = compatible_values[-2]
        curr_val = compatible_values[-1]
        if abs(prev_val) < 1e-9:
            pct_change = None
            diff = curr_val - prev_val
            trend_direction = (
                TrendDirection.STABLE.value
                if abs(diff) < 1e-9
                else (TrendDirection.INCREASED.value if diff > 0 else TrendDirection.DECREASED.value)
            )
        else:
            pct_change = round(((curr_val - prev_val) / abs(prev_val)) * 100.0, 2)
            if abs(pct_change) <= stability_pct:
                trend_direction = TrendDirection.STABLE.value
            elif pct_change > 0:
                trend_direction = TrendDirection.INCREASED.value
            else:
                trend_direction = TrendDirection.DECREASED.value

        if trend_direction == TrendDirection.STABLE.value:
            change_message = (
                f"Latest value is stable compared with your previous report "
                f"(within ±{stability_pct:g}%)."
            )
        else:
            change_message = (
                f"Latest {MSG_DIFFERS_FROM_PREVIOUS} ({trend_direction}"
                + (f" by {abs(pct_change):g}%" if pct_change is not None else "")
                + ")."
            )

    # Statistical-only IsolationForest outlier comparison over this user's own history.
    outlier_res = detect_statistical_outliers(
        compatible_values,
        min_samples=min_outlier_samples,
    )
    if outlier_res.status == "OK":
        for item in outlier_res.results:
            pt = points[compatible_point_indices[item.index]]
            pt.is_outlier = item.is_outlier
            pt.outlier_rank_score = item.relative_rank_score
            pt.outlier_label = item.label

    return TrendResponse(
        canonical_name=canonical_name,
        display_name=display_name,
        comparison_unit=comparison_unit,
        point_count=point_count,
        has_enough_for_trend=has_enough_for_trend,
        trend_direction=trend_direction,
        percent_change=pct_change,
        change_message=change_message,
        unit_mismatch_detected=unit_mismatch_detected,
        unit_mismatch_message=MSG_UNIT_MISMATCH if unit_mismatch_detected else None,
        outlier_status=outlier_res.status,
        outlier_message=outlier_res.message,
        min_outlier_samples=min_outlier_samples,
        points=points,
    )
