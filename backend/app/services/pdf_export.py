"""
PDF export service using ReportLab.
Generates inspection-ready reports for:
  - Prescription Compliance (Schedule H/H1/X)
  - Near-Expiry Batch Report
  - Smart Restock Priority List
"""
import io
from datetime import date, datetime
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (
    SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, HRFlowable
)
from reportlab.lib.enums import TA_CENTER, TA_LEFT

# ── Colour palette ──────────────────────────────────────────────────────
GREEN = colors.HexColor("#00C896")
DARK_NAVY = colors.HexColor("#0A0F1E")
LIGHT_GREY = colors.HexColor("#F5F7FA")
RED_ALERT = colors.HexColor("#FF4C4C")
ORANGE = colors.HexColor("#FFA500")


def _base_doc(buffer, title: str, landscape_mode=False):
    pagesize = landscape(A4) if landscape_mode else A4
    return SimpleDocTemplate(
        buffer, pagesize=pagesize,
        topMargin=1.5 * cm, bottomMargin=1.5 * cm,
        leftMargin=1.5 * cm, rightMargin=1.5 * cm,
        title=title,
    )


def _header_paragraph(text: str, styles) -> Paragraph:
    style = ParagraphStyle(
        "Header", parent=styles["Title"],
        textColor=DARK_NAVY, fontSize=16, spaceAfter=4,
    )
    return Paragraph(text, style)


def _sub_paragraph(text: str, styles) -> Paragraph:
    style = ParagraphStyle(
        "Sub", parent=styles["Normal"],
        textColor=colors.grey, fontSize=9, spaceAfter=12,
    )
    return Paragraph(text, style)


def _table_style(header_bg=GREEN, stripe=True) -> TableStyle:
    cmds = [
        ("BACKGROUND", (0, 0), (-1, 0), header_bg),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, 0), 9),
        ("ROWBACKGROUND", (0, 1), (-1, -1), [LIGHT_GREY, colors.white]),
        ("FONTSIZE", (0, 1), (-1, -1), 8),
        ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CCCCCC")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]
    return TableStyle(cmds)


# ── Prescription Compliance PDF ─────────────────────────────────────────
def generate_prescription_compliance_pdf(
    prescriptions: list[dict],
    pharmacy_name: str = "Pharmacy",
    from_date: date = None,
    to_date: date = None,
) -> bytes:
    buffer = io.BytesIO()
    doc = _base_doc(buffer, "Prescription Compliance Register", landscape_mode=True)
    styles = getSampleStyleSheet()
    story = []

    story.append(_header_paragraph(f"Prescription Compliance Register — {pharmacy_name}", styles))
    date_range = f"Period: {from_date or 'All'} to {to_date or date.today()}"
    story.append(_sub_paragraph(f"{date_range}   |   Generated: {datetime.now().strftime('%d-%b-%Y %H:%M')}", styles))
    story.append(HRFlowable(width="100%", thickness=1.5, color=GREEN, spaceAfter=12))

    headers = ["#", "Voucher No", "Patient Name", "Doctor", "Reg No", "Drug", "Schedule", "Qty", "Rx Date", "Flagged"]
    data = [headers]
    for i, p in enumerate(prescriptions, 1):
        flagged = "⚠ YES" if p.get("flagged") else "✓"
        data.append([
            str(i),
            p.get("sale_voucher_no", ""),
            p.get("patient_name", ""),
            p.get("doctor_name", ""),
            p.get("doctor_reg_no", ""),
            p.get("product_name", ""),
            p.get("schedule", ""),
            str(p.get("quantity", "")),
            p.get("prescription_date", ""),
            flagged,
        ])

    col_widths = [1*cm, 2.5*cm, 3.5*cm, 3.5*cm, 2.5*cm, 4*cm, 2*cm, 1.5*cm, 2.5*cm, 1.5*cm]
    t = Table(data, colWidths=col_widths, repeatRows=1)
    ts = _table_style()
    # Highlight flagged rows red
    for row_idx, p in enumerate(prescriptions, 1):
        if p.get("flagged"):
            ts.add("BACKGROUND", (0, row_idx), (-1, row_idx), colors.HexColor("#FFE4E4"))
            ts.add("TEXTCOLOR", (9, row_idx), (9, row_idx), RED_ALERT)
    t.setStyle(ts)
    story.append(t)
    story.append(Spacer(1, 0.5*cm))
    flagged_count = sum(1 for p in prescriptions if p.get("flagged"))
    story.append(_sub_paragraph(
        f"Total Records: {len(prescriptions)}   |   Flagged (Missing Rx): {flagged_count}", styles
    ))

    doc.build(story)
    return buffer.getvalue()


# ── Near-Expiry PDF ──────────────────────────────────────────────────────
def generate_expiry_report_pdf(batches: list[dict], pharmacy_name: str = "Pharmacy") -> bytes:
    buffer = io.BytesIO()
    doc = _base_doc(buffer, "Near-Expiry Report")
    styles = getSampleStyleSheet()
    story = []

    story.append(_header_paragraph(f"Near-Expiry Batch Report — {pharmacy_name}", styles))
    story.append(_sub_paragraph(f"Generated: {datetime.now().strftime('%d-%b-%Y %H:%M')}", styles))
    story.append(HRFlowable(width="100%", thickness=1.5, color=ORANGE, spaceAfter=12))

    headers = ["#", "Product", "Batch No", "Expiry Date", "Days Left", "Stock Remaining", "Urgency"]
    data = [headers]
    for i, b in enumerate(batches, 1):
        data.append([
            str(i),
            b.get("product_name", ""),
            b.get("batch_no", ""),
            b.get("expiry_date", ""),
            str(b.get("days_left", b.get("days_overdue", ""))),
            str(b.get("quantity_remaining", "")),
            b.get("urgency", "").upper(),
        ])

    col_widths = [1*cm, 5*cm, 3*cm, 2.8*cm, 2*cm, 3*cm, 2.5*cm]
    t = Table(data, colWidths=col_widths, repeatRows=1)
    ts = _table_style(header_bg=ORANGE)
    for row_idx, b in enumerate(batches, 1):
        urgency = b.get("urgency", "")
        if urgency == "critical" or urgency == "expired":
            ts.add("BACKGROUND", (0, row_idx), (-1, row_idx), colors.HexColor("#FFE4E4"))
        elif urgency == "warning":
            ts.add("BACKGROUND", (0, row_idx), (-1, row_idx), colors.HexColor("#FFF8E4"))
    t.setStyle(ts)
    story.append(t)

    doc.build(story)
    return buffer.getvalue()


# ── Restock Priority PDF ─────────────────────────────────────────────────
def generate_restock_pdf(items: list[dict], pharmacy_name: str = "Pharmacy") -> bytes:
    buffer = io.BytesIO()
    doc = _base_doc(buffer, "Restock Priority List")
    styles = getSampleStyleSheet()
    story = []

    story.append(_header_paragraph(f"Smart Restock Priority List — {pharmacy_name}", styles))
    story.append(_sub_paragraph(f"Generated: {datetime.now().strftime('%d-%b-%Y %H:%M')}", styles))
    story.append(HRFlowable(width="100%", thickness=1.5, color=GREEN, spaceAfter=12))

    headers = ["#", "Product", "Stock", "Reorder Lvl", "Daily Sales", "Days Left", "Seasonal", "Urgency"]
    data = [headers]
    for i, item in enumerate(items, 1):
        days = item.get("days_of_stock_left")
        data.append([
            str(i),
            item.get("product_name", ""),
            str(item.get("current_stock", 0)),
            str(item.get("reorder_level", "")),
            str(item.get("daily_sales_avg", "")),
            str(days) if days is not None else "—",
            "✓" if item.get("seasonal_demand") else "",
            item.get("urgency", "").upper(),
        ])

    col_widths = [1*cm, 5.5*cm, 1.8*cm, 2.2*cm, 2.2*cm, 2*cm, 2*cm, 2.2*cm]
    t = Table(data, colWidths=col_widths, repeatRows=1)
    ts = _table_style()
    for row_idx, item in enumerate(items, 1):
        if item.get("urgency") == "critical":
            ts.add("BACKGROUND", (0, row_idx), (-1, row_idx), colors.HexColor("#FFE4E4"))
        elif item.get("urgency") == "high":
            ts.add("BACKGROUND", (0, row_idx), (-1, row_idx), colors.HexColor("#FFF8E4"))
    t.setStyle(ts)
    story.append(t)

    doc.build(story)
    return buffer.getvalue()
