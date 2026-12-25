"""Background OCR and parsing task runner.
Uses Celery + Redis when USE_CELERY=true, or executes via FastAPI BackgroundTasks
for local zero-broker setups.
"""
import logging
from typing import Optional

from app.core.constants import FieldStatus, UploadStatus
from app.core.security import mask_identifier
from app.db.models import CanonicalTest, ExtractionRun, ReportResult, ReportType, SystemSetting, Upload
from app.db.session import SessionLocal
from app.services.celery_app import celery_app
from app.services.ocr.pipeline import run_extraction_pipeline
from app.services.parsers.registry import parse_report_auto
from app.services.storage import read_decrypted_upload

logger = logging.getLogger(__name__)


def _get_ocr_confidence_threshold(db) -> float:
    setting = db.query(SystemSetting).filter(SystemSetting.key == "ocr_confidence_threshold").first()
    if setting and isinstance(setting.value, (int, float)):
        return float(setting.value)
    return 0.75


def process_upload_ocr(upload_id: str, pdf_password: Optional[str] = None) -> None:
    """Decrypt file, run OCR/text-layer extraction, parse fields, and persist raw
    OCR run + unverified ReportResult rows for mandatory manual verification.

    Never stores `pdf_password`.
    """
    db = SessionLocal()
    try:
        upload = db.query(Upload).filter(Upload.id == upload_id).first()
        if not upload:
            return

        upload.status = UploadStatus.PROCESSING.value
        upload.error_code = None
        upload.error_message = None
        db.commit()

        file_bytes = read_decrypted_upload(upload.encrypted_path)
        ocr_output = run_extraction_pipeline(
            file_bytes=file_bytes,
            file_extension=upload.file_extension,
            pdf_password=pdf_password,
        )

        conf_threshold = _get_ocr_confidence_threshold(db)
        parsed = parse_report_auto(
            ocr_output=ocr_output,
            db=db,
            confidence_threshold=conf_threshold,
        )

        # Link report type record
        rt = db.query(ReportType).filter(ReportType.code == parsed.report_type).first()
        upload.report_type_id = rt.id if rt else None
        upload.report_type_detected = parsed.report_type
        upload.page_count = ocr_output.page_count
        if parsed.metadata.report_date and not upload.report_date:
            upload.report_date = parsed.metadata.report_date
        if parsed.metadata.patient_age_display:
            upload.patient_age_display = parsed.metadata.patient_age_display
        if parsed.metadata.patient_sex_display:
            upload.patient_sex_display = parsed.metadata.patient_sex_display

        needs_review_count = sum(1 for r in parsed.rows if r.status == FieldStatus.NEEDS_REVIEW.value)
        missing_count = sum(1 for r in parsed.rows if r.status == FieldStatus.MISSING.value)
        overall_conf = (
            round(sum(r.confidence for r in parsed.rows) / len(parsed.rows), 3)
            if parsed.rows
            else 0.0
        )

        # Record immutable raw OCR run (encrypted payload at rest).
        run = ExtractionRun(
            upload_id=upload.id,
            parser_name=parsed.parser_name,
            parser_version=parsed.parser_version,
            extraction_method=ocr_output.extraction_method,
            raw_ocr_payload={
                "full_text": ocr_output.full_text,
                "unrecognized": parsed.unrecognized,
                "rows": [r.to_raw_snapshot() for r in parsed.rows],
            },
            quality_metrics=ocr_output.quality_metrics,
            overall_confidence=overall_conf,
            needs_review_count=needs_review_count,
            missing_count=missing_count,
        )
        db.add(run)

        # Remove previous unverified rows if re-processing
        db.query(ReportResult).filter(
            ReportResult.upload_id == upload.id,
            ReportResult.is_verified.is_(False),
        ).delete()

        canonical_map = {
            ct.canonical_name: ct.id
            for ct in db.query(CanonicalTest).all()
        }

        for row in parsed.rows:
            db.add(
                ReportResult(
                    upload_id=upload.id,
                    canonical_test_id=canonical_map.get(row.canonical_name) if row.canonical_name else None,
                    canonical_name=row.canonical_name,
                    raw_test_name=row.raw_test_name,
                    value_text=row.value_text,
                    value_numeric_enc=str(row.value_numeric) if row.value_numeric is not None else None,
                    unit=row.unit,
                    reference_low_enc=str(row.reference_low) if row.reference_low is not None else None,
                    reference_high_enc=str(row.reference_high) if row.reference_high is not None else None,
                    reference_text=row.reference_text,
                    specimen=row.specimen,
                    method=row.method,
                    source_page=row.source_page,
                    bbox=row.bbox,
                    confidence=row.confidence,
                    status=row.status,
                    raw_ocr_snapshot=row.to_raw_snapshot(),
                    is_verified=False,
                )
            )

        # Always require explicit human verification before data is considered confirmed.
        upload.status = UploadStatus.NEEDS_VERIFICATION.value
        db.commit()
        logger.info("OCR extraction completed for upload=%s type=%s", mask_identifier(upload_id), parsed.report_type)
    except Exception:
        db.rollback()
        logger.exception("OCR processing failed for upload=%s", mask_identifier(upload_id))
        upload = db.query(Upload).filter(Upload.id == upload_id).first()
        if upload:
            upload.status = UploadStatus.FAILED.value
            upload.error_code = "OCR_PIPELINE_ERROR"
            upload.error_message = (
                "We could not automatically read this file. You can still enter values manually or upload a clearer copy."
            )
            db.commit()
    finally:
        db.close()


@celery_app.task(name="lablytics.process_upload_ocr")
def celery_process_upload_ocr(upload_id: str) -> None:
    """Celery task wrapper (note: password-protected PDFs are processed synchronously
    in memory so passwords are NEVER serialized onto the Redis broker queue)."""
    process_upload_ocr(upload_id=upload_id, pdf_password=None)
