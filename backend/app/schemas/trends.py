"""Trend and statistical outlier schemas."""
from datetime import date
from typing import List, Optional

from pydantic import BaseModel, Field

from app.core.constants import DISCLAIMER


class TrendPoint(BaseModel):
    upload_id: str
    report_date: date
    value: Optional[float] = None  # None represents missing data -> chart gap
    raw_value_text: Optional[str] = None
    unit: Optional[str] = None
    original_unit: Optional[str] = None
    converted: bool = False
    unit_mismatch: bool = False
    reference_low: Optional[float] = None
    reference_high: Optional[float] = None
    reference_text: Optional[str] = None
    range_status: str
    range_message: str
    is_outlier: Optional[bool] = None
    outlier_rank_score: Optional[float] = None  # relative ranking, NOT illness probability
    outlier_label: Optional[str] = None


class AvailableTestItem(BaseModel):
    canonical_name: str
    display_name: str
    report_type_code: Optional[str] = None
    confirmed_count: int
    latest_unit: Optional[str] = None


class AvailableTestsResponse(BaseModel):
    tests: List[AvailableTestItem]
    disclaimer: str = Field(default=DISCLAIMER)


class TrendResponse(BaseModel):
    canonical_name: str
    display_name: str
    comparison_unit: Optional[str] = None
    point_count: int
    has_enough_for_trend: bool
    trend_direction: str
    percent_change: Optional[float] = None
    change_message: str
    unit_mismatch_detected: bool = False
    unit_mismatch_message: Optional[str] = None
    outlier_status: str
    outlier_message: str
    min_outlier_samples: int
    points: List[TrendPoint]
    disclaimer: str = Field(default=DISCLAIMER)
