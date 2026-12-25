"""OCR and text extraction pipeline:
Step A: Prefer PDF embedded text layer + pdfplumber tables (highest accuracy).
Step B: For scanned PDFs or images, render pages, run OpenCV pre-processing,
        record blur/resolution heuristics, and run Tesseract OCR via pytesseract.
Step C: Return normalized page texts, table rows, bounding boxes, and quality metrics.
"""
from dataclasses import dataclass, field
from io import BytesIO
from typing import Any, Dict, List, Optional

import numpy as np

from app.core.config import get_settings
from app.services.ocr.preprocess import preprocess_for_ocr


@dataclass
class ExtractedLine:
    text: str
    page: int
    confidence: float = 0.95
    bbox: Optional[Dict[str, float]] = None
    cells: Optional[List[str]] = None


@dataclass
class OCRPipelineOutput:
    extraction_method: str  # text_layer | ocr | mixed
    page_count: int
    full_text: str
    lines: List[ExtractedLine] = field(default_factory=list)
    tables: List[Dict[str, Any]] = field(default_factory=list)
    quality_metrics: Dict[str, Any] = field(default_factory=dict)
    has_blur_warning: bool = False


def run_extraction_pipeline(
    file_bytes: bytes,
    file_extension: str,
    pdf_password: Optional[str] = None,
) -> OCRPipelineOutput:
    """Extract structured text lines and tables from PDF or image bytes."""
    ext = file_extension.lower().lstrip(".")
    if ext == "pdf":
        return _extract_from_pdf(file_bytes, pdf_password=pdf_password)
    return _extract_from_image(file_bytes)


def _extract_from_pdf(file_bytes: bytes, pdf_password: Optional[str] = None) -> OCRPipelineOutput:
    import fitz  # PyMuPDF

    doc = fitz.open(stream=file_bytes, filetype="pdf")
    try:
        if doc.needs_pass and pdf_password:
            doc.authenticate(pdf_password)

        all_lines: List[ExtractedLine] = []
        all_tables: List[Dict[str, Any]] = []
        page_texts: List[str] = []
        page_metrics: List[Dict[str, Any]] = []
        used_text_layer = False
        used_ocr = False
        has_blur = False

        # Try pdfplumber for structured table rows on text-layer PDFs
        plumber_tables_by_page: Dict[int, List[List[List[Optional[str]]]]] = {}
        try:
            import pdfplumber

            with pdfplumber.open(BytesIO(file_bytes), password=pdf_password or "") as pdoc:
                for idx, ppage in enumerate(pdoc.pages, start=1):
                    extracted_tables = ppage.extract_tables() or []
                    if extracted_tables:
                        plumber_tables_by_page[idx] = extracted_tables
        except Exception:
            plumber_tables_by_page = {}

        for page_idx in range(doc.page_count):
            page_num = page_idx + 1
            page = doc.load_page(page_idx)
            raw_text = (page.get_text("text") or "").strip()

            if len(raw_text) >= 40:
                used_text_layer = True
                page_texts.append(raw_text)

                # Extract structured table rows if pdfplumber found tables
                for tbl in plumber_tables_by_page.get(page_num, []):
                    for row in tbl:
                        cleaned = [(c or "").strip() for c in row]
                        if any(cleaned):
                            all_tables.append({"page": page_num, "cells": cleaned})
                            all_lines.append(
                                ExtractedLine(
                                    text=" | ".join(c for c in cleaned if c),
                                    page=page_num,
                                    confidence=0.96,
                                    cells=cleaned,
                                )
                            )

                # Also extract line blocks with bounding boxes from PyMuPDF
                text_dict = page.get_text("dict")
                for block in text_dict.get("blocks", []):
                    if block.get("type") != 0:
                        continue
                    for line in block.get("lines", []):
                        spans = line.get("spans", [])
                        line_text = " ".join(s.get("text", "").strip() for s in spans).strip()
                        if not line_text:
                            continue
                        bbox = line.get("bbox")
                        bbox_dict = (
                            {
                                "x0": round(float(bbox[0]), 1),
                                "y0": round(float(bbox[1]), 1),
                                "x1": round(float(bbox[2]), 1),
                                "y1": round(float(bbox[3]), 1),
                            }
                            if bbox
                            else None
                        )
                        all_lines.append(
                            ExtractedLine(
                                text=line_text,
                                page=page_num,
                                confidence=0.95,
                                bbox=bbox_dict,
                            )
                        )

                page_metrics.append(
                    {"page": page_num, "method": "text_layer", "char_count": len(raw_text)}
                )
            else:
                # Scanned page: render at 250 DPI and run OpenCV + Tesseract OCR
                used_ocr = True
                zoom = 250.0 / 72.0
                pix = page.get_pixmap(matrix=fitz.Matrix(zoom, zoom), alpha=False)
                img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
                lines, p_text, q = _ocr_numpy_image(img, page_num=page_num)
                all_lines.extend(lines)
                page_texts.append(p_text)
                if q["is_blurry"]:
                    has_blur = True
                page_metrics.append({"page": page_num, "method": "ocr", **q})

        method = (
            "mixed"
            if used_text_layer and used_ocr
            else ("ocr" if used_ocr else "text_layer")
        )
        return OCRPipelineOutput(
            extraction_method=method,
            page_count=doc.page_count,
            full_text="\n".join(page_texts),
            lines=all_lines,
            tables=all_tables,
            quality_metrics={
                "method": method,
                "pages": page_metrics,
                "has_blur_warning": has_blur,
                "warnings": [w for pm in page_metrics for w in pm.get("warnings", [])],
            },
            has_blur_warning=has_blur,
        )
    finally:
        doc.close()


def _extract_from_image(file_bytes: bytes) -> OCRPipelineOutput:
    from PIL import Image

    with Image.open(BytesIO(file_bytes)) as pil_img:
        rgb = pil_img.convert("RGB")
        img = np.array(rgb)

    lines, text, q = _ocr_numpy_image(img, page_num=1)
    return OCRPipelineOutput(
        extraction_method="ocr",
        page_count=1,
        full_text=text,
        lines=lines,
        tables=[],
        quality_metrics={
            "method": "ocr",
            "pages": [{"page": 1, "method": "ocr", **q}],
            "has_blur_warning": q["is_blurry"],
            "warnings": q.get("warnings", []),
        },
        has_blur_warning=q["is_blurry"],
    )


def _ocr_numpy_image(img_array: np.ndarray, page_num: int) -> tuple[List[ExtractedLine], str, Dict[str, Any]]:
    processed, metrics = preprocess_for_ocr(img_array)
    settings = get_settings()
    lines: List[ExtractedLine] = []
    full_lines: List[str] = []

    try:
        import pytesseract

        if settings.TESSERACT_CMD:
            pytesseract.pytesseract.tesseract_cmd = settings.TESSERACT_CMD

        data = pytesseract.image_to_data(processed, output_type=pytesseract.Output.DICT)
        # Group word tokens into visual lines
        grouped: Dict[tuple[int, int, int], List[Dict[str, Any]]] = {}
        n_items = len(data.get("text", []))
        for i in range(n_items):
            word = (data["text"][i] or "").strip()
            if not word:
                continue
            key = (data["block_num"][i], data["par_num"][i], data["line_num"][i])
            conf_raw = float(data["conf"][i])
            conf = max(0.0, min(1.0, conf_raw / 100.0)) if conf_raw >= 0 else 0.5
            grouped.setdefault(key, []).append(
                {
                    "word": word,
                    "conf": conf,
                    "x0": float(data["left"][i]),
                    "y0": float(data["top"][i]),
                    "x1": float(data["left"][i] + data["width"][i]),
                    "y1": float(data["top"][i] + data["height"][i]),
                }
            )

        for tokens in grouped.values():
            line_text = " ".join(t["word"] for t in tokens)
            avg_conf = sum(t["conf"] for t in tokens) / len(tokens)
            # Penalize confidence slightly when image blur was detected.
            if metrics.is_blurry:
                avg_conf = min(avg_conf, 0.70)
            bbox = {
                "x0": min(t["x0"] for t in tokens),
                "y0": min(t["y0"] for t in tokens),
                "x1": max(t["x1"] for t in tokens),
                "y1": max(t["y1"] for t in tokens),
            }
            lines.append(
                ExtractedLine(text=line_text, page=page_num, confidence=round(avg_conf, 3), bbox=bbox)
            )
            full_lines.append(line_text)
    except Exception:
        warnings = list(metrics.warnings)
        warnings.append(
            "OCR engine (Tesseract) is not available in this environment. You can enter values manually."
        )
        m_dict = metrics.to_dict()
        m_dict["warnings"] = warnings
        m_dict["ocr_available"] = False
        return [], "", m_dict

    m_dict = metrics.to_dict()
    m_dict["ocr_available"] = True
    return lines, "\n".join(full_lines), m_dict
