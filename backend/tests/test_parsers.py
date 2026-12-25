"""Unit tests for CBC, KFT, LFT, Lipid parsers, synonym mapping, and generic fallback."""
from app.core.constants import FieldStatus
from app.services.ocr.pipeline import ExtractedLine, OCRPipelineOutput
from app.services.parsers.registry import parse_report_auto


def _make_ocr(lines: list[tuple[str, float]], blurry: bool = False) -> OCRPipelineOutput:
    extracted = [ExtractedLine(text=t, page=1, confidence=c) for t, c in lines]
    return OCRPipelineOutput(
        extraction_method="text_layer",
        page_count=1,
        full_text="\n".join(t for t, _ in lines),
        lines=extracted,
        has_blur_warning=blurry,
    )


def test_cbc_parser_maps_synonyms_and_flags_missing_range():
    ocr = _make_ocr(
        [
            ("Complete Blood Count (CBC)", 0.99),
            ("Hb | 13.5 | g/dL | 12.0 - 16.0", 0.95),
            ("WBC | 6500 | /uL |", 0.95),  # missing reference range
            ("PLT | 240000 | /uL | 150000 - 450000", 0.62),  # low confidence
        ]
    )
    parsed = parse_report_auto(ocr)
    assert parsed.report_type == "CBC"
    assert not parsed.unrecognized
    by_name = {r.canonical_name: r for r in parsed.rows}
    assert by_name["hemoglobin"].status == FieldStatus.OK.value
    assert by_name["wbc_count"].reference_low is None
    assert by_name["wbc_count"].status == FieldStatus.MISSING.value
    assert by_name["platelet_count"].status == FieldStatus.NEEDS_REVIEW.value


def test_kft_parser_detects_kidney_panel():
    ocr = _make_ocr(
        [
            ("Kidney Function Test (KFT)", 0.99),
            ("Serum Creatinine | 0.9 | mg/dL | 0.6 - 1.2", 0.95),
            ("Urea | 25 | mg/dL | 15 - 45", 0.95),
        ]
    )
    parsed = parse_report_auto(ocr)
    assert parsed.report_type == "KFT"
    names = {r.canonical_name for r in parsed.rows}
    assert {"creatinine", "urea"}.issubset(names)


def test_lft_parser_detects_liver_panel():
    ocr = _make_ocr(
        [
            ("Liver Function Test (LFT)", 0.99),
            ("SGOT | 24 | U/L | 10 - 40", 0.96),
            ("SGPT | 28 | U/L | 7 - 45", 0.96),
        ]
    )
    parsed = parse_report_auto(ocr)
    assert parsed.report_type == "LFT"
    names = {r.canonical_name for r in parsed.rows}
    assert {"ast", "alt"}.issubset(names)


def test_lipid_parser_detects_lipid_panel():
    ocr = _make_ocr(
        [
            ("Lipid Profile", 0.99),
            ("TC | 180 | mg/dL | 125 - 200", 0.96),
            ("TG | 115 | mg/dL | 50 - 150", 0.96),
            ("HDL-C | 52 | mg/dL | 40 - 80", 0.96),
        ]
    )
    parsed = parse_report_auto(ocr)
    assert parsed.report_type == "LIPID"
    names = {r.canonical_name for r in parsed.rows}
    assert {"total_cholesterol", "triglycerides", "hdl_cholesterol"}.issubset(names)


def test_unrecognized_report_falls_back_to_generic_instead_of_failing():
    ocr = _make_ocr(
        [
            ("Mystery Custom Biomarker Panel", 0.95),
            ("Custom Alpha Factor | 42.5 | units | 10 - 50", 0.95),
        ]
    )
    parsed = parse_report_auto(ocr)
    assert parsed.report_type == "GENERIC"
    assert parsed.unrecognized is True
    assert len(parsed.rows) == 1
    assert parsed.rows[0].status == FieldStatus.NEEDS_REVIEW.value
