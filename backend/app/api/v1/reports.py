"""Report upload, listing, detail, file preview (for verification), PDF export, and delete."""
from datetime import date
from typing import Optional

from fastapi import (
    APIRouter,
    BackgroundTasks,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    Request,
    Response,
    UploadFile,
    status,
)
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.core.audit import record_audit_event
from app.core.config import get_settings
from app.core.constants import (
    DISCLAIMER,
    MSG_UNRECOGNIZED_REPORT,
    RoleName,
    UploadStatus,
)
from app.core.deps import get_client_ip, get_db, require_roles
from app.db.models import ReportResult, SystemSetting, Upload, User
from app.schemas.common import MessageResponse
from app.schemas.reports import (
    ReportDetailResponse,
    ReportListResponse,
    ReportResultView,
    UploadResponse,
    UploadSummary,
)
from app.services.export import export_report_pdf
from app.services.file_validation import FileValidationError, validate_uploaded_file
from app.services.malware_scan import get_malware_scanner
from app.services.reference_range import evaluate_against_printed_range
from app.services.storage import (
    delete_encrypted_upload,
    read_decrypted_upload,
    save_encrypted_upload,
)
from app.services.tasks import celery_process_upload_ocr, process_upload_ocr

router = APIRouter(prefix="/reports", tags=["Reports"])


def _to_summary(upload: Upload) -> UploadSummary:
    return UploadSummary(
        id=upload.id,
        original_filename=upload.original_filename,
        mime_type=upload.mime_type,
        file_extension=upload.file_extension,
        file_size_bytes=upload.file_size_bytes,
        page_count=upload.page_count,
        status=upload.status,
        error_code=upload.error_code,
        error_message=upload.error_message,
        report_date=upload.report_date,
        report_type_detected=upload.report_type_detected,
        patient_age_display=upload.patient_age_display,
        patient_sex_display=upload.patient_sex_display,
        lab_name_display=upload.lab_name_display,
        is_synthetic=upload.is_synthetic,
        verified_at=upload.verified_at,
        created_at=upload.created_at,
    )


def _get_dynamic_upload_limits(db: Session) -> tuple[int, int, list[str]]:
    settings = get_settings()
    size_mb_s = db.query(SystemSetting).filter(SystemSetting.key == "max_upload_size_mb").first()
    pages_s = db.query(SystemSetting).filter(SystemSetting.key == "max_pdf_pages").first()
    exts_s = db.query(SystemSetting).filter(SystemSetting.key == "allowed_formats").first()

    max_mb = int(size_mb_s.value) if size_mb_s and isinstance(size_mb_s.value, (int, float)) else settings.MAX_UPLOAD_SIZE_MB
    max_pages = int(pages_s.value) if pages_s and isinstance(pages_s.value, (int, float)) else settings.MAX_PDF_PAGES
    exts = list(exts_s.value) if exts_s and isinstance(exts_s.value, list) else settings.allowed_extensions_list
    return max_mb * 1024 * 1024, max_pages, exts


@router.post("", response_model=UploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_report(
    request: Request,
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    pdf_password: Optional[str] = Form(default=None),
    report_date: Optional[date] = Form(default=None),
    lab_name: Optional[str] = Form(default=None),
    run_sync: bool = Form(default=False),
    current_user: User = Depends(require_roles(RoleName.USER, RoleName.ADMIN)),
    db: Session = Depends(get_db),
):
    """Upload a PDF, PNG, or JPG/JPEG lab report.
    Validates extension, MIME type, magic bytes, size, page count, malware hook,
    and detects password-protected PDFs (never stores the PDF password).
    """
    raw_bytes = await file.read()
    max_bytes, max_pages, allowed_exts = _get_dynamic_upload_limits(db)

    try:
        validated = validate_uploaded_file(
            filename=file.filename or "",
            content_type=file.content_type,
            data=raw_bytes,
            pdf_password=pdf_password,
            max_size_bytes=max_bytes,
            max_pages=max_pages,
            allowed_extensions=allowed_exts,
        )
    except FileValidationError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail={"code": exc.code, "message": exc.message, "disclaimer": DISCLAIMER},
        ) from exc

    # Password-protected PDF detected: do NOT attempt to crack and do NOT store password.
    if validated.is_password_protected:
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={
                "status": UploadStatus.PASSWORD_REQUIRED.value,
                "code": "PASSWORD_REQUIRED",
                "message": (
                    "This PDF is password-protected. Please enter its password for this "
                    "single upload. LABLYTICS never stores your PDF password."
                ),
                "disclaimer": DISCLAIMER,
            },
        )

    # Pluggable malware scan hook
    scanner = get_malware_scanner()
    scan_result = scanner.scan(raw_bytes, filename=file.filename or "")
    if not scan_result.is_clean:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": "MALWARE_SCAN_FAILED",
                "message": scan_result.detail or "File rejected by security scan.",
                "disclaimer": DISCLAIMER,
            },
        )

    encrypted_path = save_encrypted_upload(raw_bytes, user_id=current_user.id)

    upload = Upload(
        user_id=current_user.id,
        original_filename=(file.filename or "report")[:250],
        encrypted_path=encrypted_path,
        mime_type=validated.mime_type,
        file_extension=validated.extension,
        file_size_bytes=validated.size_bytes,
        page_count=validated.page_count,
        status=UploadStatus.QUEUED.value,
        report_date=report_date,
        lab_name_display=lab_name.strip() if lab_name else None,
        is_synthetic="synthetic" in (file.filename or "").lower(),
    )
    db.add(upload)
    db.flush()

    record_audit_event(
        db,
        actor_user_id=current_user.id,
        action="REPORT_UPLOAD",
        resource_type="upload",
        resource_id=upload.id,
        ip_address=get_client_ip(request),
        metadata={
            "file_extension": validated.extension,
            "file_size_bytes": validated.size_bytes,
            "page_count": validated.page_count,
        },
    )
    db.commit()
    db.refresh(upload)

    settings = get_settings()
    # Never send a PDF password onto a broker queue; process in-memory if provided.
    if run_sync or pdf_password:
        process_upload_ocr(upload.id, pdf_password=pdf_password)
        db.refresh(upload)
    elif settings.USE_CELERY:
        try:
            celery_process_upload_ocr.delay(upload.id)
        except Exception:
            background_tasks.add_task(process_upload_ocr, upload.id, None)
    else:
        background_tasks.add_task(process_upload_ocr, upload.id, None)

    return UploadResponse(
        upload=_to_summary(upload),
        message="Report uploaded securely. Please verify extracted values before confirming.",
        disclaimer=DISCLAIMER,
    )


@router.get("", response_model=ReportListResponse)
def list_reports(
    search: Optional[str] = Query(default=None),
    report_type: Optional[str] = Query(default=None),
    status_filter: Optional[str] = Query(default=None, alias="status"),
    date_from: Optional[date] = Query(default=None),
    date_to: Optional[date] = Query(default=None),
    current_user: User = Depends(require_roles(RoleName.USER, RoleName.ADMIN)),
    db: Session = Depends(get_db),
) -> ReportListResponse:
    """List ONLY the authenticated user's own uploaded reports."""
    q = db.query(Upload).filter(Upload.user_id == current_user.id)
    if report_type:
        q = q.filter(Upload.report_type_detected == report_type.upper())
    if status_filter:
        q = q.filter(Upload.status == status_filter.upper())
    if date_from:
        q = q.filter(Upload.report_date >= date_from)
    if date_to:
        q = q.filter(Upload.report_date <= date_to)

    uploads = q.order_by(Upload.report_date.desc().nullslast(), Upload.created_at.desc()).all()
    if search:
        s_low = search.lower().strip()
        uploads = [
            u
            for u in uploads
            if s_low in (u.original_filename or "").lower()
            or s_low in (u.report_type_detected or "").lower()
            or s_low in (u.lab_name_display or "").lower()
        ]

    return ReportListResponse(
        items=[_to_summary(u) for u in uploads],
        total=len(uploads),
        disclaimer=DISCLAIMER,
    )


@router.get("/{upload_id}", response_model=ReportDetailResponse)
def get_report_detail(
    upload_id: str,
    current_user: User = Depends(require_roles(RoleName.USER, RoleName.ADMIN)),
    db: Session = Depends(get_db),
) -> ReportDetailResponse:
    upload = (
        db.query(Upload)
        .filter(Upload.id == upload_id, Upload.user_id == current_user.id)
        .first()
    )
    if not upload:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found.")

    results = db.query(ReportResult).filter(ReportResult.upload_id == upload.id).all()
    views = []
    for r in results:
        ev = evaluate_against_printed_range(r.value_numeric, r.reference_low, r.reference_high)
        views.append(
            ReportResultView(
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
                range_status=ev.status,
                range_message=ev.message,
                is_verified=r.is_verified,
                verified_at=r.verified_at,
            )
        )

    unrecognized_warning = (
        MSG_UNRECOGNIZED_REPORT if upload.report_type_detected == "GENERIC" else None
    )
    return ReportDetailResponse(
        upload=_to_summary(upload),
        results=views,
        disclaimer=DISCLAIMER,
        unrecognized_warning=unrecognized_warning,
    )


@router.get("/{upload_id}/file")
def preview_report_file(
    upload_id: str,
    page: int = Query(default=1, ge=1),
    current_user: User = Depends(require_roles(RoleName.USER, RoleName.ADMIN)),
    db: Session = Depends(get_db),
):
    """Stream decrypted image preview (or original image) strictly for the report owner
    for side-by-side manual verification.
    """
    upload = (
        db.query(Upload)
        .filter(Upload.id == upload_id, Upload.user_id == current_user.id)
        .first()
    )
    if not upload:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found.")

    raw = read_decrypted_upload(upload.encrypted_path)
    if upload.file_extension.lower() == "pdf":
        try:
            import fitz

            doc = fitz.open(stream=raw, filetype="pdf")
            try:
                idx = min(page - 1, max(0, doc.page_count - 1))
                pix = doc.load_page(idx).get_pixmap(matrix=fitz.Matrix(1.8, 1.8), alpha=False)
                png_bytes = pix.tobytes("png")
            finally:
                doc.close()
            return Response(
                content=png_bytes,
                media_type="image/png",
                headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"},
            )
        except Exception:
            return Response(
                content=raw,
                media_type="application/pdf",
                headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"},
            )

    return Response(
        content=raw,
        media_type=upload.mime_type,
        headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"},
    )


@router.get("/{upload_id}/export/pdf")
def download_report_pdf(
    upload_id: str,
    current_user: User = Depends(require_roles(RoleName.USER, RoleName.ADMIN)),
    db: Session = Depends(get_db),
):
    upload = (
        db.query(Upload)
        .filter(Upload.id == upload_id, Upload.user_id == current_user.id)
        .first()
    )
    if not upload:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found.")
    results = db.query(ReportResult).filter(ReportResult.upload_id == upload.id).all()
    pdf_bytes = export_report_pdf(upload, results)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="lablytics_report_{upload.id[:8]}.pdf"',
            "Cache-Control": "no-store",
        },
    )


@router.delete("/{upload_id}", response_model=MessageResponse)
def delete_report(
    upload_id: str,
    request: Request,
    current_user: User = Depends(require_roles(RoleName.USER, RoleName.ADMIN)),
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Delete an upload, all derived DB records, AND its encrypted file on disk."""
    upload = (
        db.query(Upload)
        .filter(Upload.id == upload_id, Upload.user_id == current_user.id)
        .first()
    )
    if not upload:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Report not found.")

    encrypted_path = upload.encrypted_path
    db.delete(upload)
    record_audit_event(
        db,
        actor_user_id=current_user.id,
        action="REPORT_DELETE",
        resource_type="upload",
        resource_id=upload_id,
        ip_address=get_client_ip(request),
    )
    db.commit()
    delete_encrypted_upload(encrypted_path)

    return MessageResponse(
        message="Report and all associated data have been permanently deleted.",
        disclaimer=DISCLAIMER,
    )
