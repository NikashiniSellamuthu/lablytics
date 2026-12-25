"""Extraction & manual verification schemas."""
from datetime import date, datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from app.core.constants import DISCLAIMER


class ExtractionRowDTO(BaseModel):
    id: Optional[str] = None
    canonical_name: Optional[str] = None
    raw_test_name: str = Field(min_length=1, max_length=200)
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
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    status: str = "OK"
    is_verified: bool = False


class ExtractionDetailResponse(BaseModel):
    upload_id: str
    upload_status: str
    page_count: int
    report_date: Optional[date] = None
    report_type_detected: Optional[str] = None
    patient_age_display: Optional[str] = None
    patient_sex_display: Optional[str] = None
    lab_name_display: Optional[str] = None
    parser_name: Optional[str] = None
    parser_version: Optional[str] = None
    extraction_method: Optional[str] = None
    quality_metrics: Dict[str, Any] = Field(default_factory=dict)
    overall_confidence: float = 0.0
    unrecognized_report: bool = False
    rows: List[ExtractionRowDTO]
    disclaimer: str = Field(default=DISCLAIMER)


class VerifyExtractionRequest(BaseModel):
    report_date: Optional[date] = None
    report_type_detected: Optional[str] = None
    patient_age_display: Optional[str] = None
    patient_sex_display: Optional[str] = None
    lab_name_display: Optional[str] = None
    rows: List[ExtractionRowDTO]


class VerifyExtractionResponse(BaseModel):
    upload_id: str
    status: str
    verified_at: datetime
    verified_row_count: int
    message: str
    disclaimer: str = Field(default=DISCLAIMER)
