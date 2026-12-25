"""Authenticated user profile, preferences, password change, and CSV export."""
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session

from app.core.audit import record_audit_event
from app.core.constants import DISCLAIMER, RoleName
from app.core.deps import get_client_ip, get_db, require_roles
from app.core.security import hash_password, verify_password
from app.db.models import Upload, User
from app.schemas.auth import (
    ChangePasswordRequest,
    UpdatePreferencesRequest,
    UserResponse,
)
from app.schemas.common import MessageResponse
from app.services.export import export_reports_csv

router = APIRouter(prefix="/me", tags=["User Profile"])


@router.get("", response_model=UserResponse)
def get_profile(
    current_user: User = Depends(require_roles(RoleName.USER, RoleName.ADMIN)),
) -> UserResponse:
    return UserResponse(
        id=current_user.id,
        email=current_user.email,
        full_name=current_user.full_name,
        role=current_user.role.name if current_user.role else RoleName.USER.value,
        is_active=current_user.is_active,
        email_verified=current_user.email_verified,
        preferred_language=current_user.preferred_language,
        created_at=current_user.created_at,
    )


@router.patch("/preferences", response_model=UserResponse)
def update_preferences(
    payload: UpdatePreferencesRequest,
    current_user: User = Depends(require_roles(RoleName.USER, RoleName.ADMIN)),
    db: Session = Depends(get_db),
) -> UserResponse:
    current_user.preferred_language = payload.preferred_language
    if payload.full_name:
        current_user.full_name = payload.full_name.strip()
    db.commit()
    db.refresh(current_user)
    return UserResponse(
        id=current_user.id,
        email=current_user.email,
        full_name=current_user.full_name,
        role=current_user.role.name if current_user.role else RoleName.USER.value,
        is_active=current_user.is_active,
        email_verified=current_user.email_verified,
        preferred_language=current_user.preferred_language,
        created_at=current_user.created_at,
    )


@router.post("/change-password", response_model=MessageResponse)
def change_password(
    payload: ChangePasswordRequest,
    request: Request,
    current_user: User = Depends(require_roles(RoleName.USER, RoleName.ADMIN)),
    db: Session = Depends(get_db),
) -> MessageResponse:
    if not verify_password(payload.current_password, current_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect.",
        )
    current_user.password_hash = hash_password(payload.new_password)
    record_audit_event(
        db,
        actor_user_id=current_user.id,
        action="PASSWORD_CHANGED",
        resource_type="user",
        resource_id=current_user.id,
        ip_address=get_client_ip(request),
    )
    db.commit()
    return MessageResponse(message="Password updated successfully.", disclaimer=DISCLAIMER)


@router.get("/export/csv")
def export_my_data_csv(
    request: Request,
    current_user: User = Depends(require_roles(RoleName.USER, RoleName.ADMIN)),
    db: Session = Depends(get_db),
):
    uploads = (
        db.query(Upload)
        .filter(Upload.user_id == current_user.id, Upload.status == "VERIFIED")
        .order_by(Upload.report_date.asc().nullslast())
        .all()
    )
    csv_text = export_reports_csv(uploads)
    record_audit_event(
        db,
        actor_user_id=current_user.id,
        action="USER_CSV_EXPORT",
        resource_type="user",
        resource_id=current_user.id,
        ip_address=get_client_ip(request),
    )
    db.commit()
    return Response(
        content=csv_text,
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": 'attachment; filename="lablytics_my_reports.csv"',
            "Cache-Control": "no-store",
        },
    )
