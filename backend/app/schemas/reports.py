"""Upload & report schemas."""
from datetime import date, datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from app.core.constants import DISCLAIMER


class UploadSummary(BaseModel):
    id: str
    original_filename: str
    mime_type: str
    file_extension: str
    file_size_bytes: int
    page_count: int
    status: str
    error_code: Optional[str] = None
    error_message: Optional[str] = None
    report_date: Optional[date] = None
    report_type_detected: Optional[str] = None
    patient_age_display: Optional[str] = None
    patient_sex_display: Optional[str] = None
    lab_name_display: Optional[str] = None
    is_synthetic: bool = False
    verified_at: Optional[datetime] = None
    created_at: datetime


class UploadResponse(BaseModel):
    upload: UploadSummary
    message: str
    disclaimer: str = Field(default=DISCLAIMER)


class ReportResultView(BaseModel):
    id: str
    canonical_name: Optional[str] = None
    raw_test_name: str
    value_text: Optional[str] = None
    value_numeric: Optional[float] = None
    unit: Optional[str] = None
    reference_low: Optional[float] = None
    reference_high: Optional[float] = None
    reference_text: Optional[str] = None
    specimen: Optional[str] = None
    method: Optional[str] = None
    source_page: Optional[int] = None
    bbox: Optional[Dict[str, Any]] = None
    confidence: float
    status: str
    range_status: str
    range_message: str
    is_verified: bool
    verified_at: Optional[datetime] = None


class ReportDetailResponse(BaseModel):
    upload: UploadSummary
    results: List[ReportResultView]
    disclaimer: str = Field(default=DISCLAIMER)
    unrecognized_warning: Optional[str] = None


class ReportListResponse(BaseModel):
    items: List[UploadSummary]
    total: int
    disclaimer: str = Field(default=DISCLAIMER)
