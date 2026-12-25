"""Parser registry: selects the best matching report family parser or falls back
to GenericFallbackParser for manual entry instead of failing.
"""
from typing import List, Optional
from sqlalchemy.orm import Session

from app.services.ocr.pipeline import OCRPipelineOutput
from app.services.parsers.base import BaseReportParser, ParsedReport
from app.services.parsers.cbc_parser import CBCParser
from app.services.parsers.generic_parser import GenericFallbackParser
from app.services.parsers.kft_parser import KFTParser
from app.services.parsers.lft_parser import LFTParser
from app.services.parsers.lipid_parser import LipidParser


def get_registered_parsers(db: Optional[Session] = None) -> List[BaseReportParser]:
    return [
        CBCParser(db=db),
        KFTParser(db=db),
        LFTParser(db=db),
        LipidParser(db=db),
    ]


def parse_report_auto(
    ocr_output: OCRPipelineOutput,
    db: Optional[Session] = None,
    confidence_threshold: Optional[float] = None,
    min_match_score: float = 0.25,
) -> ParsedReport:
    """Detect the report family automatically and parse rows.
    If no parser matches confidently, returns GenericFallbackParser output
    with unrecognized=True so the UI guides the user to manual verification.
    """
    parsers = get_registered_parsers(db=db)
    scored = [(p.match_score(ocr_output.full_text), p) for p in parsers]
    scored.sort(key=lambda item: item[0], reverse=True)

    best_score, best_parser = scored[0]
    if best_score >= min_match_score:
        parsed = best_parser.parse(ocr_output, confidence_threshold=confidence_threshold)
        if parsed.rows:
            return parsed

    # Fall back gracefully instead of failing.
    return GenericFallbackParser().parse(ocr_output, confidence_threshold=confidence_threshold)
