"""Central safety disclaimer, allowed wording, enums, and constants."""
from enum import Enum

# CRITICAL SAFETY PRINCIPLE: This exact disclaimer MUST appear on every
# analysis API response, results view, PDF export, and CSV export.
DISCLAIMER = (
    "LABLYTICS only helps you read and track values printed on your lab report. "
    "It does not diagnose conditions or recommend treatment. "
    "Please consult a qualified doctor for interpretation."
)

# Allowed non-diagnostic phrasing constants.
MSG_REF_RANGE_NOT_PROVIDED = "Reference range not provided on this report"
MSG_OUTSIDE_RANGE = "value is outside the reference range printed on your report"
MSG_WITHIN_RANGE = "value is within the reference range printed on your report"
MSG_DIFFERS_FROM_PREVIOUS = "value differs from your previous reports"
MSG_STATISTICAL_OUTLIER = "Statistical outlier compared with your previous values."
MSG_NOT_OUTLIER = "Within typical variation of your previous values."
MSG_NOT_ENOUGH_OUTLIER_DATA = "Not enough data for statistical comparison."
MSG_UPLOAD_ANOTHER_FOR_TRENDS = "Upload another report to see trends."
MSG_UNIT_MISMATCH = "Unit differs from previous reports; automatic conversion not available."
MSG_UNRECOGNIZED_REPORT = (
    "Report type not recognized. Please verify or enter values manually."
)

# Forbidden diagnostic terms that must NEVER appear in dynamic UI/API analysis messages.
FORBIDDEN_DIAGNOSTIC_TERMS = (
    "disease detected",
    "cancer risk",
    "diabetic",
    "diagnosis:",
    "you have ",
    "prescribe",
    "recommended dose",
    "take medication",
    "clinical diagnosis",
    "abnormal disease",
    "normal disease",
)

ALLOWED_MIME_TYPES = {
    "application/pdf",
    "image/png",
    "image/jpeg",
    "image/jpg",
}


class RoleName(str, Enum):
    USER = "USER"
    ADMIN = "ADMIN"


class UploadStatus(str, Enum):
    QUEUED = "QUEUED"
    PROCESSING = "PROCESSING"
    NEEDS_VERIFICATION = "NEEDS_VERIFICATION"
    PASSWORD_REQUIRED = "PASSWORD_REQUIRED"
    VERIFIED = "VERIFIED"
    FAILED = "FAILED"


class FieldStatus(str, Enum):
    OK = "OK"
    NEEDS_REVIEW = "NEEDS_REVIEW"
    MISSING = "MISSING"


class RangeStatus(str, Enum):
    WITHIN_RANGE = "WITHIN_RANGE"
    OUTSIDE_LOW = "OUTSIDE_LOW"
    OUTSIDE_HIGH = "OUTSIDE_HIGH"
    NO_REFERENCE_RANGE = "NO_REFERENCE_RANGE"
    NON_NUMERIC = "NON_NUMERIC"


class TrendDirection(str, Enum):
    INCREASED = "increased"
    DECREASED = "decreased"
    STABLE = "stable"
    INSUFFICIENT_DATA = "insufficient_data"
