"""Extraction retrieval and mandatory manual verification endpoints."""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.audit import record_audit_event
from app.core.constants import DISCLAIMER, FieldStatus, RoleName, UploadStatus
from app.core.deps import get_client_ip, get_db, require_roles
from app.db.models import CanonicalTest, ExtractionRun, ReportResult, ReportType, Upload, User
from app.schemas.extraction import (
    ExtractionDetailResponse,
    ExtractionRowDTO,
    VerifyExtractionRequest,
    VerifyExtractionResponse,
)
from app.services.parsers.base import parse_numeric_value

router = APIRouter(prefix="/reports", tags=["Extraction & Verification"])


@router.get("/{upload_id}/extraction", response_model=ExtractionDetailResponse)
def get_extraction(
    upload_id: str,
    current_user: User = Depends(require_roles(RoleName.USER, RoleName.ADMIN)),
    db: Session = Depends(get_db),
) -> ExtractionDetailResponse:
    upload = (
        db.query(Upload)
        .filter(Upload.id == upload_id, Upload.user_id == current_user.id)
        .first()
    )
    if not upload:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found.")

    latest_run = (
        db.query(ExtractionRun)
        .filter(ExtractionRun.upload_id == upload.id)
        .order_by(ExtractionRun.created_at.desc())
        .first()
    )
    rows = db.query(ReportResult).filter(ReportResult.upload_id == upload.id).all()

    return ExtractionDetailResponse(
        upload_id=upload.id,
        upload_status=upload.status,
        page_count=upload.page_count,
        report_date=upload.report_date,
        report_type_detected=upload.report_type_detected,
        patient_age_display=upload.patient_age_display,
        patient_sex_display=upload.patient_sex_display,
        lab_name_display=upload.lab_name_display,
        parser_name=latest_run.parser_name if latest_run else None,
        parser_version=latest_run.parser_version if latest_run else None,
        extraction_method=latest_run.extraction_method if latest_run else None,
        quality_metrics=latest_run.quality_metrics if latest_run else {},
        overall_confidence=latest_run.overall_confidence if latest_run else 0.0,
        unrecognized_report=(upload.report_type_detected == "GENERIC"),
        rows=[
            ExtractionRowDTO(
                id=r.id,
                canonical_name=r.canonical_name,
                raw_test_name=r.raw_test_name,
                value_text=r.value_text,
                value_numeric=r.value_numeric,
                unit=r.unit,
                reference_low=r.reference_low,
                reference_high=r.reference_high,
                reference_text=r.reference_text,
                specimen=r.specimen,
                method=r.method,
                source_page=r.source_page,
                bbox=r.bbox,
                confidence=r.confidence,
                status=r.status,
                is_verified=r.is_verified,
            )
            for r in rows
        ],
        disclaimer=DISCLAIMER,
    )


@router.put("/{upload_id}/extraction/verify", response_model=VerifyExtractionResponse)
def verify_extraction(
    upload_id: str,
    payload: VerifyExtractionRequest,
    request: Request,
    current_user: User = Depends(require_roles(RoleName.USER, RoleName.ADMIN)),
    db: Session = Depends(get_db),
) -> VerifyExtractionResponse:
    """Confirm user-verified values.

    Raw OCR output remains preserved inside ExtractionRun.raw_ocr_payload and
    ReportResult.raw_ocr_snapshot; verified values are saved with verified_by_id
    and verified_at timestamp.
    """
    upload = (
        db.query(Upload)
        .filter(Upload.id == upload_id, Upload.user_id == current_user.id)
        .first()
    )
    if not upload:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found.")

    now = datetime.now(timezone.utc)
    if payload.report_date is not None:
        upload.report_date = payload.report_date
    if payload.report_type_detected is not None:
        rt_code = payload.report_type_detected.upper().strip()
        upload.report_type_detected = rt_code
        rt = db.query(ReportType).filter(ReportType.code == rt_code).first()
        if rt:
            upload.report_type_id = rt.id
    if payload.patient_age_display is not None:
        upload.patient_age_display = payload.patient_age_display
    if payload.patient_sex_display is not None:
        upload.patient_sex_display = payload.patient_sex_display
    if payload.lab_name_display is not None:
        upload.lab_name_display = payload.lab_name_display

    existing_by_id = {
        r.id: r
        for r in db.query(ReportResult).filter(ReportResult.upload_id == upload.id).all()
    }
    canonical_map = {ct.canonical_name: ct.id for ct in db.query(CanonicalTest).all()}

    keep_ids: set[str] = set()
    for row in payload.rows:
        val_num = (
            row.value_numeric
            if row.value_numeric is not None
            else parse_numeric_value(row.value_text)
        )
        # Recompute reference text if bounds were edited without text.
        ref_text = row.reference_text
        if not ref_text and (row.reference_low is not None or row.reference_high is not None):
            if row.reference_low is not None and row.reference_high is not None:
                ref_text = f"{row.reference_low:g} - {row.reference_high:g}"
            elif row.reference_high is not None:
                ref_text = f"< {row.reference_high:g}"
            elif row.reference_low is not None:
                ref_text = f"> {row.reference_low:g}"

        # Mark status OK once user explicitly verifies a row with a value.
        row_status = FieldStatus.OK.value if (row.value_text and row.unit) else FieldStatus.MISSING.value

        if row.id and row.id in existing_by_id:
            target = existing_by_id[row.id]
            keep_ids.add(target.id)
            target.canonical_name = row.canonical_name
            target.canonical_test_id = (
                canonical_map.get(row.canonical_name) if row.canonical_name else None
            )
            target.raw_test_name = row.raw_test_name.strip()
            target.value_text = row.value_text
            target.value_numeric_enc = str(val_num) if val_num is not None else None
            target.unit = row.unit
            target.reference_low_enc = (
                str(row.reference_low) if row.reference_low is not None else None
            )
            target.reference_high_enc = (
                str(row.reference_high) if row.reference_high is not None else None
            )
            target.reference_text = ref_text
            target.specimen = row.specimen
            target.method = row.method
            target.source_page = row.source_page
            target.status = row_status
            target.is_verified = True
            target.verified_by_id = current_user.id
            target.verified_at = now
        else:
            new_row = ReportResult(
                upload_id=upload.id,
                canonical_test_id=(
                    canonical_map.get(row.canonical_name) if row.canonical_name else None
                ),
                canonical_name=row.canonical_name,
                raw_test_name=row.raw_test_name.strip(),
                value_text=row.value_text,
                value_numeric_enc=str(val_num) if val_num is not None else None,
                unit=row.unit,
                reference_low_enc=(
                    str(row.reference_low) if row.reference_low is not None else None
                ),
                reference_high_enc=(
                    str(row.reference_high) if row.reference_high is not None else None
                ),
                reference_text=ref_text,
                specimen=row.specimen,
                method=row.method,
                source_page=row.source_page or 1,
                bbox=row.bbox,
                confidence=1.0,  # Manually added/confirmed by user
                status=row_status,
                raw_ocr_snapshot=None,
                is_verified=True,
                verified_by_id=current_user.id,
                verified_at=now,
            )
            db.add(new_row)
            db.flush()
            keep_ids.add(new_row.id)

    # Delete rows the user explicitly removed during verification
    for existing_id, existing_row in existing_by_id.items():
        if existing_id not in keep_ids:
            db.delete(existing_row)

    upload.status = UploadStatus.VERIFIED.value
    upload.verified_at = now
    upload.verified_by_id = current_user.id

    record_audit_event(
        db,
        actor_user_id=current_user.id,
        action="EXTRACTION_VERIFIED",
        resource_type="upload",
        resource_id=upload.id,
        ip_address=get_client_ip(request),
        metadata={"verified_row_count": len(payload.rows)},
    )
    db.commit()

    return VerifyExtractionResponse(
        upload_id=upload.id,
        status=upload.status,
        verified_at=now,
        verified_row_count=len(payload.rows),
        message="Extracted values verified and saved to your history.",
        disclaimer=DISCLAIMER,
    )
