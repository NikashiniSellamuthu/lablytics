"""Admin Portal endpoints.

Privacy safeguard:
- Admins see ONLY aggregated metrics and upload metadata by default.
- Accessing a user's report content requires a dedicated POST action with an
  explicit reason (min 10 chars) which writes an immutable AuditLog record.
"""
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from sqlalchemy.orm import Session

from app.core.audit import record_audit_event
from app.core.constants import DISCLAIMER, FieldStatus, RoleName, UploadStatus
from app.core.deps import get_client_ip, get_db, require_roles
from app.core.security import hash_password
from app.db.models import (
    AuditLog,
    CanonicalTest,
    MLModelRecord,
    ReportResult,
    ReportType,
    Role,
    SynonymChangeHistory,
    SystemSetting,
    TestSynonym,
    Upload,
    User,
)
from app.schemas.admin import (
    AdminContentAccessRequest,
    AdminDashboardStats,
    AdminResetPasswordRequest,
    AdminSettingUpdateRequest,
    AdminUploadMetadataItem,
    AdminUserItem,
    AdminUserUpdateRequest,
    AuditLogItem,
    MLModelItem,
    ParserVersionBumpRequest,
    SynonymCreateRequest,
)
from app.schemas.common import MessageResponse
from app.services.parsers.synonym_loader import normalize_test_name

router = APIRouter(
    prefix="/admin",
    tags=["Admin"],
    dependencies=[Depends(require_roles(RoleName.ADMIN))],
)


@router.get("/stats", response_model=AdminDashboardStats)
def get_admin_dashboard(db: Session = Depends(get_db)) -> AdminDashboardStats:
    total_users = db.query(User).count()
    active_users = db.query(User).filter(User.is_active.is_(True)).count()
    uploads = db.query(Upload).all()
    total_uploads = len(uploads)

    now = datetime.now(timezone.utc)
    today_date = now.date()
    uploads_today = sum(1 for u in uploads if u.created_at.date() == today_date)

    processed = [
        u
        for u in uploads
        if u.status in (UploadStatus.NEEDS_VERIFICATION.value, UploadStatus.VERIFIED.value, UploadStatus.FAILED.value)
    ]
    succeeded = [u for u in processed if u.status != UploadStatus.FAILED.value]
    ocr_success_rate = round((len(succeeded) / len(processed)) * 100.0, 1) if processed else 100.0

    results = db.query(ReportResult).all()
    needs_review = sum(1 for r in results if r.status == FieldStatus.NEEDS_REVIEW.value)
    needs_review_rate = round((needs_review / len(results)) * 100.0, 1) if results else 0.0

    failed_reasons = dict(
        Counter(u.error_code or "UNKNOWN_ERROR" for u in uploads if u.status == UploadStatus.FAILED.value)
    )

    # Aggregated uploads per day for last 14 days (no report content)
    day_counts: Counter[str] = Counter()
    for i in range(13, -1, -1):
        d = (now - timedelta(days=i)).date().isoformat()
        day_counts[d] = 0
    for u in uploads:
        d = u.created_at.date().isoformat()
        if d in day_counts:
            day_counts[d] += 1
    uploads_by_day = [{"date": d, "count": c} for d, c in sorted(day_counts.items())]

    return AdminDashboardStats(
        total_users=total_users,
        active_users=active_users,
        total_uploads=total_uploads,
        uploads_today=uploads_today,
        ocr_success_rate=ocr_success_rate,
        needs_review_rate=needs_review_rate,
        failed_upload_reasons=failed_reasons,
        uploads_by_day=uploads_by_day,
        disclaimer=DISCLAIMER,
    )


@router.get("/users")
def list_users(
    search: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    users = db.query(User).order_by(User.created_at.desc()).all()
    items = []
    for u in users:
        if search:
            s = search.lower().strip()
            if s not in u.email.lower() and s not in (u.full_name or "").lower():
                continue
        cnt = db.query(Upload).filter(Upload.user_id == u.id).count()
        items.append(
            AdminUserItem(
                id=u.id,
                email=u.email,
                full_name=u.full_name,
                role=u.role.name if u.role else RoleName.USER.value,
                is_active=u.is_active,
                email_verified=u.email_verified,
                upload_count=cnt,
                created_at=u.created_at,
            )
        )
    return {"items": items, "total": len(items), "disclaimer": DISCLAIMER}


@router.patch("/users/{user_id}", response_model=MessageResponse)
def update_user(
    user_id: str,
    payload: AdminUserUpdateRequest,
    request: Request,
    admin: User = Depends(require_roles(RoleName.ADMIN)),
    db: Session = Depends(get_db),
) -> MessageResponse:
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    changes = {}
    if payload.is_active is not None:
        user.is_active = payload.is_active
        changes["is_active"] = payload.is_active
    if payload.role is not None:
        role = db.query(Role).filter(Role.name == payload.role).first()
        if not role:
            raise HTTPException(status_code=400, detail="Role not found.")
        user.role_id = role.id
        changes["role"] = payload.role

    record_audit_event(
        db,
        actor_user_id=admin.id,
        action="ADMIN_UPDATE_USER",
        resource_type="user",
        resource_id=user.id,
        ip_address=get_client_ip(request),
        metadata=changes,
    )
    db.commit()
    return MessageResponse(message="User account updated.", disclaimer=DISCLAIMER)


@router.post("/users/{user_id}/reset-password", response_model=MessageResponse)
def reset_user_password(
    user_id: str,
    payload: AdminResetPasswordRequest,
    request: Request,
    admin: User = Depends(require_roles(RoleName.ADMIN)),
    db: Session = Depends(get_db),
) -> MessageResponse:
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
    user.password_hash = hash_password(payload.new_password)
    user.failed_login_attempts = 0
    user.locked_until = None
    record_audit_event(
        db,
        actor_user_id=admin.id,
        action="ADMIN_RESET_PASSWORD",
        resource_type="user",
        resource_id=user.id,
        ip_address=get_client_ip(request),
    )
    db.commit()
    return MessageResponse(message="User password reset successfully.", disclaimer=DISCLAIMER)


@router.get("/uploads")
def list_upload_metadata(
    status_filter: Optional[str] = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
):
    """Metadata-only view of upload queue & failures (NO filenames, NO report content)."""
    q = db.query(Upload)
    if status_filter:
        q = q.filter(Upload.status == status_filter.upper())
    uploads = q.order_by(Upload.created_at.desc()).limit(200).all()
    items = [
        AdminUploadMetadataItem(
            id=u.id,
            user_id=u.user_id,
            file_extension=u.file_extension,
            mime_type=u.mime_type,
            file_size_bytes=u.file_size_bytes,
            page_count=u.page_count,
            status=u.status,
            error_code=u.error_code,
            report_type_detected=u.report_type_detected,
            created_at=u.created_at,
            updated_at=u.updated_at,
        )
        for u in uploads
    ]
    return {"items": items, "total": len(items), "disclaimer": DISCLAIMER}


@router.post("/uploads/{upload_id}/content-access")
def admin_access_report_content_logged(
    upload_id: str,
    payload: AdminContentAccessRequest,
    request: Request,
    admin: User = Depends(require_roles(RoleName.ADMIN)),
    db: Session = Depends(get_db),
):
    """Explicit break-glass admin read of a report's content.
    Requires a written reason and ALWAYS creates an immutable audit log entry.
    """
    upload = db.query(Upload).filter(Upload.id == upload_id).first()
    if not upload:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Upload not found.")

    record_audit_event(
        db,
        actor_user_id=admin.id,
        action="ADMIN_CONTENT_ACCESS",
        resource_type="upload",
        resource_id=upload.id,
        reason=payload.reason.strip(),
        ip_address=get_client_ip(request),
        metadata={"owner_user_id": upload.user_id},
    )
    db.commit()

    results = db.query(ReportResult).filter(ReportResult.upload_id == upload.id).all()
    return {
        "upload_id": upload.id,
        "report_type_detected": upload.report_type_detected,
        "status": upload.status,
        "access_logged": True,
        "results": [
            {
                "raw_test_name": r.raw_test_name,
                "canonical_name": r.canonical_name,
                "value_text": r.value_text,
                "unit": r.unit,
                "reference_text": r.reference_text,
                "status": r.status,
            }
            for r in results
        ],
        "disclaimer": DISCLAIMER,
    }


@router.get("/parsers")
def list_parsers_and_synonyms(db: Session = Depends(get_db)):
    report_types = db.query(ReportType).order_by(ReportType.code.asc()).all()
    payload = []
    for rt in report_types:
        tests = (
            db.query(CanonicalTest)
            .filter(CanonicalTest.report_type_id == rt.id)
            .order_by(CanonicalTest.canonical_name.asc())
            .all()
        )
        t_items = []
        for t in tests:
            syns = (
                db.query(TestSynonym)
                .filter(TestSynonym.canonical_test_id == t.id)
                .order_by(TestSynonym.synonym.asc())
                .all()
            )
            t_items.append(
                {
                    "id": t.id,
                    "canonical_name": t.canonical_name,
                    "display_name": t.display_name,
                    "default_unit": t.default_unit,
                    "synonyms": [{"id": s.id, "synonym": s.synonym, "source": s.source} for s in syns],
                }
            )
        payload.append(
            {
                "id": rt.id,
                "code": rt.code,
                "display_name": rt.display_name,
                "parser_version": rt.parser_version,
                "is_active": rt.is_active,
                "updated_at": rt.updated_at,
                "tests": t_items,
            }
        )

    history = (
        db.query(SynonymChangeHistory)
        .order_by(SynonymChangeHistory.created_at.desc())
        .limit(50)
        .all()
    )
    return {
        "parsers": payload,
        "history": [
            {
                "id": h.id,
                "report_type_code": h.report_type_code,
                "canonical_name": h.canonical_name,
                "action": h.action,
                "previous_value": h.previous_value,
                "new_value": h.new_value,
                "created_at": h.created_at,
            }
            for h in history
        ],
        "disclaimer": DISCLAIMER,
    }


@router.post("/parsers/{report_type_code}/version", response_model=MessageResponse)
def bump_parser_version(
    report_type_code: str,
    payload: ParserVersionBumpRequest,
    request: Request,
    admin: User = Depends(require_roles(RoleName.ADMIN)),
    db: Session = Depends(get_db),
) -> MessageResponse:
    rt = db.query(ReportType).filter(ReportType.code == report_type_code.upper()).first()
    if not rt:
        raise HTTPException(status_code=404, detail="Parser report type not found.")
    old_ver = rt.parser_version
    rt.parser_version = payload.parser_version.strip()
    db.add(
        SynonymChangeHistory(
            actor_user_id=admin.id,
            report_type_code=rt.code,
            canonical_name="__parser__",
            action="VERSION_BUMP",
            previous_value=old_ver,
            new_value=rt.parser_version,
        )
    )
    record_audit_event(
        db,
        actor_user_id=admin.id,
        action="PARSER_VERSION_UPDATED",
        resource_type="report_type",
        resource_id=rt.code,
        ip_address=get_client_ip(request),
        metadata={"from": old_ver, "to": rt.parser_version},
    )
    db.commit()
    return MessageResponse(message=f"Updated {rt.code} parser version to {rt.parser_version}.", disclaimer=DISCLAIMER)


@router.post("/parsers/tests/{canonical_test_id}/synonyms", response_model=MessageResponse)
def add_synonym(
    canonical_test_id: str,
    payload: SynonymCreateRequest,
    request: Request,
    admin: User = Depends(require_roles(RoleName.ADMIN)),
    db: Session = Depends(get_db),
) -> MessageResponse:
    ct = db.query(CanonicalTest).filter(CanonicalTest.id == canonical_test_id).first()
    if not ct:
        raise HTTPException(status_code=404, detail="Canonical test not found.")
    norm = normalize_test_name(payload.synonym)
    exists = (
        db.query(TestSynonym)
        .filter(
            TestSynonym.canonical_test_id == ct.id,
            TestSynonym.synonym_normalized == norm,
        )
        .first()
    )
    if exists:
        raise HTTPException(status_code=409, detail="Synonym already exists for this test.")
    db.add(
        TestSynonym(
            canonical_test_id=ct.id,
            synonym=payload.synonym.strip(),
            synonym_normalized=norm,
            source="admin",
        )
    )
    db.add(
        SynonymChangeHistory(
            actor_user_id=admin.id,
            report_type_code=ct.report_type.code if ct.report_type else None,
            canonical_name=ct.canonical_name,
            action="ADD",
            new_value=payload.synonym.strip(),
        )
    )
    record_audit_event(
        db,
        actor_user_id=admin.id,
        action="SYNONYM_ADDED",
        resource_type="canonical_test",
        resource_id=ct.canonical_name,
        ip_address=get_client_ip(request),
        metadata={"synonym": payload.synonym.strip()},
    )
    db.commit()
    return MessageResponse(message="Synonym added successfully.", disclaimer=DISCLAIMER)


@router.delete("/parsers/synonyms/{synonym_id}", response_model=MessageResponse)
def delete_synonym(
    synonym_id: str,
    request: Request,
    admin: User = Depends(require_roles(RoleName.ADMIN)),
    db: Session = Depends(get_db),
) -> MessageResponse:
    syn = db.query(TestSynonym).filter(TestSynonym.id == synonym_id).first()
    if not syn:
        raise HTTPException(status_code=404, detail="Synonym not found.")
    ct = syn.canonical_test
    db.add(
        SynonymChangeHistory(
            actor_user_id=admin.id,
            report_type_code=ct.report_type.code if (ct and ct.report_type) else None,
            canonical_name=ct.canonical_name if ct else "unknown",
            action="DELETE",
            previous_value=syn.synonym,
        )
    )
    record_audit_event(
        db,
        actor_user_id=admin.id,
        action="SYNONYM_DELETED",
        resource_type="test_synonym",
        resource_id=syn.id,
        ip_address=get_client_ip(request),
    )
    db.delete(syn)
    db.commit()
    return MessageResponse(message="Synonym removed.", disclaimer=DISCLAIMER)


@router.get("/models")
def list_ml_models(db: Session = Depends(get_db)):
    records = db.query(MLModelRecord).order_by(MLModelRecord.created_at.desc()).all()
    model_card_path = Path(__file__).resolve().parents[4] / "ml" / "model_card.md"
    model_card_text = model_card_path.read_text(encoding="utf-8") if model_card_path.exists() else ""
    return {
        "models": [
            MLModelItem(
                id=m.id,
                model_name=m.model_name,
                version=m.version,
                algorithm=m.algorithm,
                training_data_source=m.training_data_source,
                metrics=m.metrics,
                model_card_path=m.model_card_path,
                is_active=m.is_active,
                created_at=m.created_at,
            )
            for m in records
        ],
        "model_card_markdown": model_card_text,
        "disclaimer": DISCLAIMER,
    }


@router.post("/models/retrain", response_model=MessageResponse)
def retrain_synthetic_model(
    request: Request,
    admin: User = Depends(require_roles(RoleName.ADMIN)),
    db: Session = Depends(get_db),
) -> MessageResponse:
    """Retrain the demonstration cohort IsolationForest strictly on SYNTHETIC data."""
    from ml.train_synthetic_cohort import train_and_save

    meta = train_and_save()
    version = f"1.0.{db.query(MLModelRecord).count()}"
    db.add(
        MLModelRecord(
            model_name="synthetic_cohort_isolation_forest",
            version=version,
            algorithm="IsolationForest",
            training_data_source="SYNTHETIC",
            metrics=meta.get("metrics", {}),
            artifact_path=meta.get("artifact_path"),
            model_card_path="ml/model_card.md",
            is_active=True,
        )
    )
    record_audit_event(
        db,
        actor_user_id=admin.id,
        action="ML_MODEL_RETRAINED",
        resource_type="ml_model",
        resource_id=version,
        reason="Admin triggered synthetic cohort IsolationForest retrain",
        ip_address=get_client_ip(request),
    )
    db.commit()
    return MessageResponse(
        message=f"Retrained synthetic demonstration model (version {version}).",
        disclaimer=DISCLAIMER,
    )


@router.get("/audit-logs")
def list_audit_logs(
    action: Optional[str] = Query(default=None),
    resource_type: Optional[str] = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    db: Session = Depends(get_db),
):
    q = db.query(AuditLog)
    if action:
        q = q.filter(AuditLog.action == action)
    if resource_type:
        q = q.filter(AuditLog.resource_type == resource_type)
    logs = q.order_by(AuditLog.created_at.desc()).limit(limit).all()
    return {
        "items": [
            AuditLogItem(
                id=l.id,
                actor_user_id=l.actor_user_id,
                action=l.action,
                resource_type=l.resource_type,
                resource_id=l.resource_id,
                reason=l.reason,
                ip_address=l.ip_address,
                event_metadata=l.event_metadata or {},
                created_at=l.created_at,
            )
            for l in logs
        ],
        "disclaimer": DISCLAIMER,
    }


@router.get("/audit-logs/export")
def export_audit_logs_csv(db: Session = Depends(get_db)):
    import csv
    from io import StringIO

    logs = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(1000).all()
    buf = StringIO()
    writer = csv.writer(buf)
    writer.writerow(["Timestamp", "Actor ID", "Action", "Resource Type", "Resource ID", "Reason", "IP"])
    for l in logs:
        writer.writerow(
            [
                l.created_at.isoformat(),
                l.actor_user_id or "",
                l.action,
                l.resource_type,
                l.resource_id or "",
                l.reason or "",
                l.ip_address or "",
            ]
        )
    return Response(
        content=buf.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="lablytics_audit_logs.csv"'},
    )


@router.get("/settings")
def get_system_settings(db: Session = Depends(get_db)):
    items = db.query(SystemSetting).order_by(SystemSetting.key.asc()).all()
    return {
        "items": [
            {
                "key": s.key,
                "value": s.value,
                "description": s.description,
                "updated_at": s.updated_at,
            }
            for s in items
        ],
        "disclaimer": DISCLAIMER,
    }


@router.put("/settings/{key}", response_model=MessageResponse)
def update_system_setting(
    key: str,
    payload: AdminSettingUpdateRequest,
    request: Request,
    admin: User = Depends(require_roles(RoleName.ADMIN)),
    db: Session = Depends(get_db),
) -> MessageResponse:
    allowed_keys = {
        "max_upload_size_mb",
        "max_pdf_pages",
        "ocr_confidence_threshold",
        "allowed_formats",
        "trend_stability_threshold_pct",
        "min_outlier_samples",
    }
    if key not in allowed_keys:
        raise HTTPException(status_code=400, detail="Unknown setting key.")

    setting = db.query(SystemSetting).filter(SystemSetting.key == key).first()
    if not setting:
        setting = SystemSetting(key=key, value=payload.value, description=payload.description)
        db.add(setting)
    else:
        setting.value = payload.value
        if payload.description is not None:
            setting.description = payload.description
    setting.updated_by_id = admin.id

    record_audit_event(
        db,
        actor_user_id=admin.id,
        action="SYSTEM_SETTING_UPDATED",
        resource_type="system_setting",
        resource_id=key,
        ip_address=get_client_ip(request),
        metadata={"new_value": payload.value},
    )
    db.commit()
    return MessageResponse(message=f"Setting '{key}' updated.", disclaimer=DISCLAIMER)
