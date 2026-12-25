#!/usr/bin/env python3
"""Generate realistic SYNTHETIC CBC, KFT, LFT, and Lipid Profile reports
as PDFs and images (including clean, blurred, rotated, and noisy variants)
for OCR, parser, and ML outlier-detection testing.

ALL data is 100% synthetic with fake patient names/IDs and a visible watermark:
    "SYNTHETIC - NOT A REAL REPORT"
"""
import argparse
from datetime import date, timedelta
from pathlib import Path
import random
from typing import Dict, List, Tuple

from PIL import Image, ImageDraw, ImageFilter, ImageFont
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

WATERMARK_TEXT = "SYNTHETIC - NOT A REAL REPORT"

# Clearly labeled SYNTHETIC test fixture templates (NOT clinical guidance).
SYNTHETIC_TEMPLATES: Dict[str, Dict] = {
    "CBC": {
        "title": "Complete Blood Count (CBC)",
        "rows": [
            ("Hemoglobin", 13.8, 0.9, "g/dL", 12.0, 16.0),
            ("RBC Count", 4.7, 0.3, "million/uL", 4.2, 5.8),
            ("WBC Count", 6800, 900, "/uL", 4000, 11000),
            ("Platelet Count", 245000, 28000, "/uL", 150000, 450000),
            ("Hematocrit", 41.2, 2.2, "%", 36.0, 48.0),
            ("MCV", 88.5, 3.0, "fL", 80.0, 100.0),
            ("MCH", 29.4, 1.2, "pg", 27.0, 32.0),
            ("MCHC", 33.4, 0.8, "g/dL", 32.0, 36.0),
        ],
    },
    "KFT": {
        "title": "Kidney Function Test (KFT)",
        "rows": [
            ("Urea", 26.0, 4.5, "mg/dL", 15.0, 45.0),
            ("Serum Creatinine", 0.9, 0.12, "mg/dL", 0.6, 1.2),
            ("Uric Acid", 5.2, 0.7, "mg/dL", 3.5, 7.2),
            ("Sodium", 139.0, 2.0, "mEq/L", 135.0, 145.0),
            ("Potassium", 4.1, 0.25, "mEq/L", 3.5, 5.1),
            ("Chloride", 101.0, 2.0, "mEq/L", 98.0, 107.0),
        ],
    },
    "LFT": {
        "title": "Liver Function Test (LFT)",
        "rows": [
            ("Total Bilirubin", 0.8, 0.15, "mg/dL", 0.2, 1.2),
            ("Direct Bilirubin", 0.2, 0.05, "mg/dL", 0.0, 0.4),
            ("AST (SGOT)", 24.0, 5.0, "U/L", 10.0, 40.0),
            ("ALT (SGPT)", 26.0, 6.0, "U/L", 7.0, 45.0),
            ("Alkaline Phosphatase", 78.0, 12.0, "U/L", 40.0, 130.0),
            ("Total Protein", 7.1, 0.3, "g/dL", 6.0, 8.3),
            ("Albumin", 4.2, 0.2, "g/dL", 3.5, 5.2),
        ],
    },
    "LIPID": {
        "title": "Lipid Profile",
        "rows": [
            ("Total Cholesterol", 182.0, 15.0, "mg/dL", 125.0, 200.0),
            ("Triglycerides", 118.0, 20.0, "mg/dL", 50.0, 150.0),
            ("HDL Cholesterol", 52.0, 5.0, "mg/dL", 40.0, 80.0),
            ("LDL Cholesterol", 106.0, 12.0, "mg/dL", 60.0, 130.0),
            ("VLDL Cholesterol", 24.0, 4.0, "mg/dL", 10.0, 30.0),
        ],
    },
}


def generate_rows(report_type: str, rng: random.Random, inject_outlier: bool = False) -> List[Tuple]:
    rows = []
    for idx, (name, mean, sd, unit, low, high) in enumerate(SYNTHETIC_TEMPLATES[report_type]["rows"]):
        val = round(rng.gauss(mean, sd), 2 if mean < 20 else 1)
        if inject_outlier and idx == 0:
            val = round(high + 2.5 * sd, 2 if mean < 20 else 1)
        if unit == "/uL":
            val = float(int(max(100, val)))
        # Intentionally omit one reference range occasionally in synthetic data if needed
        ref_str = f"{low} - {high}"
        rows.append((name, f"{val:g}", unit, ref_str))
    return rows


def _draw_watermark(canvas, doc) -> None:
    canvas.saveState()
    canvas.setFont("Helvetica-Bold", 34)
    canvas.setFillColor(colors.Color(0.85, 0.2, 0.2, alpha=0.16))
    canvas.translate(A4[0] / 2, A4[1] / 2)
    canvas.rotate(40)
    canvas.drawCentredString(0, 0, WATERMARK_TEXT)
    canvas.restoreState()


def write_synthetic_pdf(out_path: Path, report_type: str, report_date: date, patient_id: str, rows: List[Tuple]) -> None:
    styles = getSampleStyleSheet()
    doc = SimpleDocTemplate(str(out_path), pagesize=A4)
    elements = [
        Paragraph(f"<b>{WATERMARK_TEXT}</b>", styles["Title"]),
        Paragraph(f"<b>{SYNTHETIC_TEMPLATES[report_type]['title']}</b>", styles["Heading2"]),
        Paragraph(
            f"Lab Name: Synthetic Diagnostics Fixture Lab | "
            f"Patient Name: Test Person {patient_id} | "
            f"Patient ID: {patient_id} | "
            f"Report Date: {report_date.isoformat()}",
            styles["Normal"],
        ),
        Spacer(1, 16),
    ]
    table_data = [["Test Name", "Result", "Unit", "Reference Range"]] + [list(r) for r in rows]
    table = Table(table_data, colWidths=[190, 90, 90, 120])
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 10),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    elements.append(table)
    elements.append(Spacer(1, 20))
    elements.append(
        Paragraph(
            f"<i>{WATERMARK_TEXT}. For software testing only.</i>",
            styles["Normal"],
        )
    )
    doc.build(elements, onFirstPage=_draw_watermark, onLaterPages=_draw_watermark)


def write_synthetic_image(
    out_path: Path,
    report_type: str,
    report_date: date,
    patient_id: str,
    rows: List[Tuple],
    variant: str = "clean",
    rng: random.Random | None = None,
) -> None:
    width, height = 1200, 1500
    img = Image.new("RGB", (width, height), color=(255, 255, 255))
    draw = ImageDraw.Draw(img)
    try:
        font_title = ImageFont.truetype("DejaVuSans-Bold.ttf", 34)
        font_body = ImageFont.truetype("DejaVuSans.ttf", 24)
        font_header = ImageFont.truetype("DejaVuSans-Bold.ttf", 26)
    except OSError:
        font_title = ImageFont.load_default()
        font_body = ImageFont.load_default()
        font_header = ImageFont.load_default()

    draw.text((60, 50), WATERMARK_TEXT, fill=(200, 40, 40), font=font_title)
    draw.text((60, 115), SYNTHETIC_TEMPLATES[report_type]["title"], fill=(15, 23, 42), font=font_title)
    draw.text(
        (60, 175),
        f"Patient: Test Person {patient_id}  |  ID: {patient_id}  |  Date: {report_date.isoformat()}",
        fill=(51, 65, 85),
        font=font_body,
    )

    y = 260
    draw.line((60, y - 10, 1140, y - 10), fill=(15, 23, 42), width=2)
    draw.text((70, y), "Test Name", fill=(15, 23, 42), font=font_header)
    draw.text((520, y), "Result", fill=(15, 23, 42), font=font_header)
    draw.text((710, y), "Unit", fill=(15, 23, 42), font=font_header)
    draw.text((900, y), "Reference Range", fill=(15, 23, 42), font=font_header)
    y += 50
    draw.line((60, y - 10, 1140, y - 10), fill=(100, 116, 139), width=1)

    for name, val, unit, ref in rows:
        draw.text((70, y), name, fill=(15, 23, 42), font=font_body)
        draw.text((520, y), str(val), fill=(15, 23, 42), font=font_body)
        draw.text((710, y), str(unit), fill=(15, 23, 42), font=font_body)
        draw.text((900, y), str(ref), fill=(15, 23, 42), font=font_body)
        y += 56

    draw.text((60, height - 100), WATERMARK_TEXT, fill=(200, 40, 40), font=font_header)

    if variant == "blurred":
        img = img.filter(ImageFilter.GaussianBlur(radius=2.4))
    elif variant == "rotated":
        img = img.rotate(4.5, expand=False, fillcolor=(255, 255, 255))
    elif variant == "noisy":
        local_rng = rng or random.Random(42)
        pixels = img.load()
        for _ in range(35000):
            x = local_rng.randint(0, width - 1)
            yy = local_rng.randint(0, height - 1)
            shade = local_rng.randint(120, 220)
            pixels[x, yy] = (shade, shade, shade)

    img.save(out_path)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate synthetic lab report fixtures.")
    parser.add_argument(
        "--out-dir",
        default=str(Path(__file__).resolve().parents[1] / "backend" / "tests" / "fixtures" / "synthetic"),
        help="Destination directory for synthetic PDFs and images.",
    )
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--series-count", type=int, default=6, help="Reports per family for ML testing.")
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    rng = random.Random(args.seed)
    base_date = date(2026, 1, 10)

    for report_type in ["CBC", "KFT", "LFT", "LIPID"]:
        for i in range(args.series_count):
            rpt_date = base_date + timedelta(days=30 * i)
            patient_id = f"SYN-{report_type}-001"
            rows = generate_rows(report_type, rng, inject_outlier=(i == args.series_count - 1))
            pdf_path = out_dir / f"synthetic_{report_type.lower()}_{i + 1:02d}.pdf"
            write_synthetic_pdf(pdf_path, report_type, rpt_date, patient_id, rows)

        # Image variants for OCR robustness tests
        sample_rows = generate_rows(report_type, rng)
        for variant in ["clean", "blurred", "rotated", "noisy"]:
            img_path = out_dir / f"synthetic_{report_type.lower()}_{variant}.png"
            write_synthetic_image(
                img_path,
                report_type,
                base_date,
                f"SYN-{report_type}-IMG",
                sample_rows,
                variant=variant,
                rng=rng,
            )

    print(f"Generated synthetic lab report fixtures in {out_dir}")


if __name__ == "__main__":
    main()
