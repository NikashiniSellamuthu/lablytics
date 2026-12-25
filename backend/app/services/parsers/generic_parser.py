"""Generic fallback parser for unrecognized report types.
Surfaces candidate rows for manual review instead of failing hard.
"""
from typing import List, Optional

from app.services.ocr.pipeline import OCRPipelineOutput
from app.services.parsers.base import (
    BaseReportParser,
    ParsedReport,
    ParsedRow,
    SKIP_ROW_KEYWORDS,
    _parse_line_cells,
    evaluate_field_status,
    extract_metadata_from_text,
    parse_numeric_value,
    parse_reference_range,
)


class GenericFallbackParser(BaseReportParser):
    report_type = "GENERIC"
    parser_name = "generic_fallback_parser"
    parser_version = "1.0.0"

    def match_score(self, full_text: str) -> float:
        return 0.0

    def parse(
        self,
        ocr_output: OCRPipelineOutput,
        confidence_threshold: Optional[float] = None,
    ) -> ParsedReport:
        rows: List[ParsedRow] = []
        seen: set[str] = set()

        for line in ocr_output.lines:
            lower = line.text.strip().lower()
            if not lower or any(kw in lower for kw in SKIP_ROW_KEYWORDS):
                continue
            parsed = _parse_line_cells(line)
            if not parsed:
                continue
            raw_name, val_text, unit, ref_text = parsed
            val_num = parse_numeric_value(val_text)
            if val_num is None:
                continue
            key = f"{raw_name.lower()}:{line.page}"
            if key in seen:
                continue
            seen.add(key)

            ref_low, ref_high, ref_clean = parse_reference_range(ref_text)
            # Mark unrecognized report rows slightly lower confidence so users verify carefully.
            conf = round(min(float(line.confidence), 0.72), 3)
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
                    canonical_name=None,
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
            report_type="GENERIC",
            parser_name=self.parser_name,
            parser_version=self.parser_version,
            rows=rows,
            metadata=extract_metadata_from_text(ocr_output.full_text),
            unrecognized=True,
        )
