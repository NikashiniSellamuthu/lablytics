"""Admin Portal schemas (metadata-first; never exposes patient report content by default)."""
from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from app.core.constants import DISCLAIMER


class AdminDashboardStats(BaseModel):
    total_users: int
    active_users: int
    total_uploads: int
    uploads_today: int
    ocr_success_rate: float
    needs_review_rate: float
    failed_upload_reasons: Dict[str, int]
    uploads_by_day: List[Dict[str, Any]]
    disclaimer: str = Field(default=DISCLAIMER)


class AdminUserItem(BaseModel):
    id: str
    email: str
    full_name: str
    role: str
    is_active: bool
    email_verified: bool
    upload_count: int
    created_at: datetime


class AdminUserUpdateRequest(BaseModel):
    is_active: Optional[bool] = None
    role: Optional[str] = Field(default=None, pattern="^(USER|ADMIN)$")


class AdminResetPasswordRequest(BaseModel):
    new_password: str = Field(min_length=8, max_length=128)


class AdminUploadMetadataItem(BaseModel):
    id: str
    user_id: str
    file_extension: str
    mime_type: str
    file_size_bytes: int
    page_count: int
    status: str
    error_code: Optional[str] = None
    report_type_detected: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class AdminContentAccessRequest(BaseModel):
    reason: str = Field(min_length=10, max_length=500)


class SynonymCreateRequest(BaseModel):
    synonym: str = Field(min_length=1, max_length=160)


class ParserVersionBumpRequest(BaseModel):
    parser_version: str = Field(min_length=1, max_length=32)


class AdminSettingUpdateRequest(BaseModel):
    value: Any
    description: Optional[str] = None


class AuditLogItem(BaseModel):
    id: str
    actor_user_id: Optional[str] = None
    action: str
    resource_type: str
    resource_id: Optional[str] = None
    reason: Optional[str] = None
    ip_address: Optional[str] = None
    event_metadata: Dict[str, Any]
    created_at: datetime


class MLModelItem(BaseModel):
    id: str
    model_name: str
    version: str
    algorithm: str
    training_data_source: str
    metrics: Dict[str, Any]
    model_card_path: str
    is_active: bool
    created_at: datetime
