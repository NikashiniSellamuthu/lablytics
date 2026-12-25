"""CSV and PDF export services with the mandatory safety disclaimer on every export."""
import csv
from io import BytesIO, StringIO
from typing import List

from app.core.constants import DISCLAIMER
from app.db.models import ReportResult, Upload
from app.services.reference_range import evaluate_against_printed_range


def export_reports_csv(uploads: List[Upload]) -> str:
    """Export user's confirmed report results to CSV with disclaimer header."""
    buf = StringIO()
    writer = csv.writer(buf)
    writer.writerow(["DISCLAIMER", DISCLAIMER])
    writer.writerow([])
    writer.writerow(
        [
            "Report Date",
            "Report Type",
            "Test Name",
            "Canonical Name",
            "Value",
            "Unit",
            "Printed Ref Low",
            "Printed Ref High",
            "Printed Ref Text",
            "Range Status",
            "Range Note",
            "Verification Status",
            "Verified At",
        ]
    )
    for upload in uploads:
        r_date = upload.report_date.isoformat() if upload.report_date else ""
        r_type = upload.report_type_detected or "GENERIC"
        for res in upload.results:
            if not res.is_verified:
                continue
            ev = evaluate_against_printed_range(
                res.value_numeric, res.reference_low, res.reference_high
            )
            writer.writerow(
                [
                    r_date,
                    r_type,
                    res.raw_test_name,
                    res.canonical_name or "",
                    res.value_text or "",
                    res.unit or "",
                    res.reference_low if res.reference_low is not None else "",
                    res.reference_high if res.reference_high is not None else "",
                    res.reference_text or "",
                    ev.status,
                    ev.message,
                    res.status,
                    res.verified_at.isoformat() if res.verified_at else "",
                ]
            )
    return buf.getvalue()


def export_report_pdf(upload: Upload, results: List[ReportResult]) -> bytes:
    """Generate a clean summary PDF for a single report including the disclaimer."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    bio = BytesIO()
    doc = SimpleDocTemplate(bio, pagesize=A4, title="LABLYTICS Report Summary")
    styles = getSampleStyleSheet()

    elements = [
        Paragraph("<b>LABLYTICS — Verified Lab Report Summary</b>", styles["Title"]),
        Spacer(1, 6),
        Paragraph(f"<b>Important Notice:</b> {DISCLAIMER}", styles["Normal"]),
        Spacer(1, 12),
        Paragraph(
            f"Report Date: {upload.report_date.isoformat() if upload.report_date else 'Not specified'} | "
            f"Report Type: {upload.report_type_detected or 'GENERIC'} | "
            f"Status: {upload.status}",
            styles["Normal"],
        ),
        Spacer(1, 14),
    ]

    table_data = [["Test", "Value", "Unit", "Printed Reference Range", "Range Status"]]
    for r in results:
        ev = evaluate_against_printed_range(r.value_numeric, r.reference_low, r.reference_high)
        ref_str = r.reference_text or "Not provided on report"
        table_data.append(
            [
                r.raw_test_name,
                r.value_text or "—",
                r.unit or "—",
                ref_str,
                ev.status,
            ]
        )

    table = Table(table_data, colWidths=[150, 65, 65, 130, 100])
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f766e")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f0fdfa")]),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    elements.append(table)
    elements.append(Spacer(1, 18))
    elements.append(Paragraph(f"<i>{DISCLAIMER}</i>", styles["Normal"]))

    doc.build(elements)
    return bio.getvalue()
