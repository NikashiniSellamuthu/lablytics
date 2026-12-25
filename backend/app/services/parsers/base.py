"""Base parser interface and shared row-parsing helpers.

Medical-adjacent rules enforced here:
- Never silently fill missing fields (value, unit, or reference range -> None, status=MISSING).
- If blur is detected or confidence < threshold (default 0.75), status=NEEDS_REVIEW.
- Reference ranges are extracted ONLY from text printed on the report itself.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import date
import re
from typing import Any, Dict, List, Optional, Tuple

from app.core.config import get_settings
from app.core.constants import FieldStatus
from app.services.ocr.pipeline import ExtractedLine, OCRPipelineOutput
from app.services.parsers.synonym_loader import normalize_test_name

REF_RANGE_RE = re.compile(
    r"^\s*(?P<low>\d+(?:\.\d+)?)\s*(?:-|–|to)\s*(?P<high>\d+(?:\.\d+)?)\s*$",
    re.IGNORECASE,
)
LESS_THAN_RE = re.compile(r"^\s*(?:<|<=|below|up\s*to)\s*(?P<high>\d+(?:\.\d+)?)\s*$", re.IGNORECASE)
GREATER_THAN_RE = re.compile(r"^\s*(?:>|>=|above)\s*(?P<low>\d+(?:\.\d+)?)\s*$", re.IGNORECASE)
NUMERIC_RE = re.compile(r"^-?\d+(?:,\d{3})*(?:\.\d+)?$")
DATE_RE = re.compile(r"\b(\d{4}-\d{2}-\d{2}|\d{2}[/-]\d{2}[/-]\d{4})\b")
AGE_RE = re.compile(r"\bAge\s*[:\-]?\s*(\d{1,3}\s*(?:yrs?|years?|y)?)\b", re.IGNORECASE)
SEX_RE = re.compile(r"\b(?:Sex|Gender)\s*[:\-]?\s*(Male|Female|M|F|Other)\b", re.IGNORECASE)

# Skip header/footer noise rows
SKIP_ROW_KEYWORDS = (
    "test name",
    "parameter",
    "investigation",
    "reference range",
    "bio ref",
    "result",
    "synthetic - not a real report",
    "patient name",
    "report date",
    "for software testing only",
)


@dataclass
class ParsedRow:
    canonical_name: Optional[str]
    raw_test_name: str
    value_text: Optional[str]
    value_numeric: Optional[float]
    unit: Optional[str]
    reference_low: Optional[float]
    reference_high: Optional[float]
    reference_text: Optional[str]
    specimen: Optional[str] = None
    method: Optional[str] = None
    source_page: Optional[int] = None
    bbox: Optional[Dict[str, float]] = None
    confidence: float = 0.0
    status: str = FieldStatus.NEEDS_REVIEW.value

    def to_raw_snapshot(self) -> Dict[str, Any]:
        return {
            "canonical_name": self.canonical_name,
            "raw_test_name": self.raw_test_name,
            "value_text": self.value_text,
            "value_numeric": self.value_numeric,
            "unit": self.unit,
            "reference_low": self.reference_low,
            "reference_high": self.reference_high,
            "reference_text": self.reference_text,
            "source_page": self.source_page,
            "bbox": self.bbox,
            "confidence": self.confidence,
            "status": self.status,
        }


@dataclass
class ParsedReportMetadata:
    report_date: Optional[date] = None
    patient_age_display: Optional[str] = None
    patient_sex_display: Optional[str] = None
    lab_name_display: Optional[str] = None


@dataclass
class ParsedReport:
    report_type: str
    parser_name: str
    parser_version: str
    rows: List[ParsedRow] = field(default_factory=list)
    metadata: ParsedReportMetadata = field(default_factory=ParsedReportMetadata)
    unrecognized: bool = False


def parse_numeric_value(raw: Optional[str]) -> Optional[float]:
    if raw is None:
        return None
    cleaned = raw.strip().replace(",", "")
    if not cleaned:
        return None
    if NUMERIC_RE.match(cleaned):
        try:
            return float(cleaned)
        except ValueError:
            return None
    return None


def parse_reference_range(raw: Optional[str]) -> Tuple[Optional[float], Optional[float], Optional[str]]:
    """Parse reference range printed on the report WITHOUT inventing defaults."""
    if not raw or not raw.strip():
        return None, None, None
    text = raw.strip()
    m = REF_RANGE_RE.match(text)
    if m:
        low, high = float(m.group("low")), float(m.group("high"))
        if low <= high:
            return low, high, text
    m_lt = LESS_THAN_RE.match(text)
    if m_lt:
        return None, float(m_lt.group("high")), text
    m_gt = GREATER_THAN_RE.match(text)
    if m_gt:
        return float(m_gt.group("low")), None, text
    return None, None, text


def evaluate_field_status(
    *,
    value_text: Optional[str],
    unit: Optional[str],
    reference_text: Optional[str],
    confidence: float,
    has_blur_warning: bool,
    confidence_threshold: Optional[float] = None,
) -> str:
    """Assign OK, NEEDS_REVIEW, or MISSING conservatively."""
    threshold = (
        confidence_threshold
        if confidence_threshold is not None
        else get_settings().OCR_CONFIDENCE_THRESHOLD
    )
    # Never guess or silently fill absent fields.
    if not value_text or not unit or not reference_text:
        return FieldStatus.MISSING.value
    if has_blur_warning or confidence < threshold:
        return FieldStatus.NEEDS_REVIEW.value
    return FieldStatus.OK.value


def extract_metadata_from_text(full_text: str) -> ParsedReportMetadata:
    """Extract optional display metadata (age/sex are NEVER used to compute ranges)."""
    meta = ParsedReportMetadata()
    m_date = DATE_RE.search(full_text)
    if m_date:
        raw_d = m_date.group(1)
        try:
            if "-" in raw_d and len(raw_d.split("-")[0]) == 4:
                meta.report_date = date.fromisoformat(raw_d)
            else:
                sep = "/" if "/" in raw_d else "-"
                parts = raw_d.split(sep)
                if len(parts) == 3 and len(parts[2]) == 4:
                    day, month, year = int(parts[0]), int(parts[1]), int(parts[2])
                    meta.report_date = date(year, month, day)
        except ValueError:
            pass
    m_age = AGE_RE.search(full_text)
    if m_age:
        meta.patient_age_display = m_age.group(1).strip()
    m_sex = SEX_RE.search(full_text)
    if m_sex:
        meta.patient_sex_display = m_sex.group(1).strip()
    return meta


def _parse_line_cells(line: ExtractedLine) -> Optional[Tuple[str, Optional[str], Optional[str], Optional[str]]]:
    """Extract (raw_name, value_text, unit, reference_text) from table cells or free text."""
    if line.cells and len(line.cells) >= 2:
        cells = [c.strip() for c in line.cells if c is not None]
        raw_name = cells[0]
        if not raw_name:
            return None
        val = cells[1] if len(cells) >= 2 and cells[1] else None
        unit = cells[2] if len(cells) >= 3 and cells[2] else None
        ref = cells[3] if len(cells) >= 4 and cells[3] else None
        return raw_name, val, unit, ref

    text = line.text.strip()
    if not text:
        return None
    if "|" in text:
        parts = [p.strip() for p in text.split("|")]
        if len(parts) >= 2:
            raw_name = parts[0]
            val = parts[1] or None
            unit = parts[2] if len(parts) >= 3 and parts[2] else None
            ref = parts[3] if len(parts) >= 4 and parts[3] else None
            return raw_name, val, unit, ref

    # Fallback regex for whitespace-separated rows: "Hemoglobin   13.8   g/dL   12.0 - 16.0"
    m = re.match(
        r"^(?P<name>[A-Za-z][A-Za-z0-9\s\-\(\)/\.]+?)\s+"
        r"(?P<val>-?\d+(?:,\d{3})*(?:\.\d+)?)"
        r"(?:\s+(?P<unit>[%A-Za-zµμ/0-9\^]+))?"
        r"(?:\s+(?P<ref>(?:\d+(?:\.\d+)?\s*(?:-|–|to)\s*\d+(?:\.\d+)?|[<>]=?\s*\d+(?:\.\d+)?)))?\s*$",
        text,
        re.IGNORECASE,
    )
    if m:
        return (
            m.group("name").strip(),
            m.group("val").strip() if m.group("val") else None,
            m.group("unit").strip() if m.group("unit") else None,
            m.group("ref").strip() if m.group("ref") else None,
        )
    return None


class BaseReportParser(ABC):
    report_type: str = "GENERIC"
    parser_name: str = "base"
    parser_version: str = "1.0.0"

    @abstractmethod
    def match_score(self, full_text: str) -> float:
        """Return score in [0, 1] indicating likelihood this parser matches the report."""
        raise NotImplementedError

    @abstractmethod
    def parse(
        self,
        ocr_output: OCRPipelineOutput,
        confidence_threshold: Optional[float] = None,
    ) -> ParsedReport:
        raise NotImplementedError


class ConfigDrivenReportParser(BaseReportParser):
    """Base parser driven by a versioned YAML synonym configuration."""

    def __init__(self, config: Dict[str, Any], synonym_map: Dict[str, str]) -> None:
        self.config = config
        self.synonym_map = synonym_map
        self.report_type = config["report_type"]
        self.parser_name = f"{self.report_type.lower()}_parser"
        self.parser_version = str(config.get("parser_version", "1.0.0"))
        self.header_keywords = [k.lower() for k in config.get("header_keywords", [])]

    def match_score(self, full_text: str) -> float:
        text_lower = full_text.lower()
        score = 0.0
        for kw in self.header_keywords:
            if kw in text_lower:
                score += 0.5
                break
        # Count distinct synonym hits in text
        hits = 0
        for syn in set(self.synonym_map.keys()):
            if len(syn) >= 3 and re.search(rf"\b{re.escape(syn)}\b", text_lower):
                hits += 1
        score += min(0.5, hits * 0.1)
        return min(1.0, score)

    def parse(
        self,
        ocr_output: OCRPipelineOutput,
        confidence_threshold: Optional[float] = None,
    ) -> ParsedReport:
        rows: List[ParsedRow] = []
        seen_keys: set[str] = set()

        for line in ocr_output.lines:
            lower_line = line.text.strip().lower()
            if not lower_line or any(kw in lower_line for kw in SKIP_ROW_KEYWORDS):
                continue

            parsed_cells = _parse_line_cells(line)
            if not parsed_cells:
                continue
            raw_name, val_text, unit, ref_text = parsed_cells
            norm = normalize_test_name(raw_name)
            canonical = self.synonym_map.get(norm)
            if canonical is None:
                continue

            dedup_key = f"{canonical}:{line.page}"
            if dedup_key in seen_keys:
                continue
            seen_keys.add(dedup_key)

            val_num = parse_numeric_value(val_text)
            ref_low, ref_high, ref_clean = parse_reference_range(ref_text)
            conf = round(float(line.confidence), 3)
            status = evaluate_field_status(
                value_text=val_text,
                unit=unit,
                reference_text=ref_clean,
                confidence=conf,
                has_blur_warning=ocr_output.has_blur_warning,
                confidence_threshold=confidence_threshold,
            )

            rows.append(
                ParsedRow(
                    canonical_name=canonical,
                    raw_test_name=raw_name,
                    value_text=val_text,
                    value_numeric=val_num,
                    unit=unit,
                    reference_low=ref_low,
                    reference_high=ref_high,
                    reference_text=ref_clean,
                    source_page=line.page,
                    bbox=line.bbox,
                    confidence=conf,
                    status=status,
                )
            )

        return ParsedReport(
            report_type=self.report_type,
            parser_name=self.parser_name,
            parser_version=self.parser_version,
            rows=rows,
            metadata=extract_metadata_from_text(ocr_output.full_text),
            unrecognized=False,
        )
