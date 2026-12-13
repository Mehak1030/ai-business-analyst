"""
Report builders: a PDF report and an Excel workbook with the key results.
PDF needs:  pip install reportlab      Excel uses openpyxl (already installed).
"""

import io
from datetime import date

import pandas as pd

RED, INK, MUTED, LIGHT = "#C0392B", "#0A0A0A", "#6B6B6B", "#F5F3EF"
EXCEL_ROW_CAP = 20_000  # rows of clean data copied into the Excel workbook


def _txt(value):
    """PDF fonts only know basic characters: swap anything unusual for a safe version."""
    text = str(value).replace("→", "->").replace("÷", "/").replace("×", "x").replace("–", "-").replace("—", "-")
    return text.encode("latin-1", "replace").decode("latin-1").replace("&", "&amp;").replace("<", "&lt;")


def _money(value):
    return f"{value:,.0f}"


def _kpis(quality, sales, profit):
    totals = sales.get("totals", {})
    pt = profit.get("profit_totals") or {}
    rows = [("Total sales", _money(totals.get("total_sales", 0))),
            ("Orders", f"{totals.get('orders', 0):,}"),
            ("Avg order value", _money(totals.get("average_order_value", 0)))]
    if pt:
        rows += [("Total profit", _money(pt["total_profit"])), ("Profit margin", f"{pt['profit_margin_%']}%")]
    rows.append(("Data quality", f"{quality['quality_score']}/100"))
    return rows


def _chart_images(sales, profit):
    """[(title, png_bytes, width/height), ...] or [] if matplotlib is not installed."""
    try:
        from PIL import Image as PILImage

        from core.charts import make_charts
    except ImportError:
        return []
    images = []
    for title, png in make_charts(sales, profit):
        w, h = PILImage.open(io.BytesIO(png)).size
        images.append((title, png, w / h))
    return images


# ---------------------------------------------------------------- PDF

def build_pdf_report(file_name, quality, sales, profit, review):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import (Image, KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table,
                                    TableStyle)

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm,
                            topMargin=16 * mm, bottomMargin=16 * mm, title=f"Business report: {file_name}")
    width = A4[0] - 36 * mm
    body = ParagraphStyle("body", fontName="Helvetica", fontSize=10, leading=14, textColor=colors.HexColor(INK))
    small = ParagraphStyle("small", parent=body, fontSize=8.5, leading=12, textColor=colors.HexColor(MUTED))
    h2 = ParagraphStyle("h2", parent=body, fontName="Helvetica-Bold", fontSize=14, leading=18, spaceBefore=12,
                        spaceAfter=6, textColor=colors.HexColor(RED), keepWithNext=1)
    h3 = ParagraphStyle("h3", parent=body, fontName="Helvetica-Bold", fontSize=11, leading=15)
    white = ParagraphStyle("white", parent=body, textColor=colors.white)
    title = ParagraphStyle("title", parent=white, fontName="Helvetica-Bold", fontSize=20, leading=26)

    date_range = sales.get("date_range") or {}
    period = f"{date_range.get('from', '?')} to {date_range.get('to', '?')}" if date_range else "n/a"
    story = []

    # header band
    header = Table([[Paragraph("AI Business Analyst Report", title)],
                    [Paragraph(_txt(f"{file_name}  |  {period}  |  generated {date.today():%d %B %Y}"), white)]],
                   colWidths=[width])
    header.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(RED)),
                                ("LEFTPADDING", (0, 0), (-1, -1), 14), ("TOPPADDING", (0, 0), (-1, 0), 14),
                                ("BOTTOMPADDING", (0, -1), (-1, -1), 14)]))
    story += [header, Spacer(1, 10)]

    # KPI tiles
    kpis = _kpis(quality, sales, profit)
    cells = [Paragraph(f'<font size=8 color="{MUTED}">{_txt(k)}</font><br/><font size=14><b>{_txt(v)}</b></font>', body)
             for k, v in kpis]
    tiles = Table([cells], colWidths=[width / len(cells)] * len(cells))
    tiles.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), colors.HexColor(LIGHT)),
                               ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#DDD8CF")),
                               ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.white),
                               ("TOPPADDING", (0, 0), (-1, -1), 8), ("BOTTOMPADDING", (0, 0), (-1, -1), 8)]))
    story.append(tiles)

    # charts: the same graphs as the dashboard
    charts = _chart_images(sales, profit)
    if charts:
        story.append(Paragraph("Charts", h2))
        wide = [c for c in charts if c[2] > 1.6]
        pairs = [c for c in charts if c[2] <= 1.6]
        for _, png, ratio in wide:
            story += [Image(io.BytesIO(png), width=width, height=width / ratio), Spacer(1, 8)]
        half = (width - 6 * mm) / 2
        for i in range(0, len(pairs), 2):
            row = [Image(io.BytesIO(png), width=half, height=half / ratio) for _, png, ratio in pairs[i:i + 2]]
            if len(row) == 1:
                row.append("")
            grid = Table([row], colWidths=[half + 3 * mm, half + 3 * mm])
            grid.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0)]))
            story += [grid, Spacer(1, 8)]

    story.append(Paragraph("Key findings", h2))
    for finding in sales["findings"] + profit["findings"]:
        story.append(Paragraph(f"&bull; {_txt(finding)}", body))

    story.append(Paragraph("Recommendations (verified by the Reviewer Agent)", h2))
    recs = review["approved_recommendations"]
    if not recs:
        story.append(Paragraph("No recommendations needed.", body))
    for number, rec in enumerate(recs, 1):
        tone = {"High": "#C2456B", "Medium": "#B7791F", "Low": "#1F8A5F"}[rec["priority"]]
        parts = [Paragraph(f'<font color="{tone}"><b>{_txt(rec["priority"]).upper()} PRIORITY</b></font>'
                           f'  <font color="{MUTED}">{_txt(rec["area"])}</font>', small),
                 Paragraph(f"{number}. {_txt(rec['title'])}", h3),
                 Paragraph(_txt(rec["action"]), body)]
        parts += [Paragraph(f"- {_txt(e)}", small) for e in rec["evidence"]]
        parts += [Paragraph(f"<b>Expected impact:</b> {_txt(rec['expected_impact'])}", small),
                  Paragraph(f"<b>How to measure:</b> {_txt(rec['how_to_measure'])}", small)]
        card = Table([[parts]], colWidths=[width])
        card.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#DDD8CF")),
                                  ("LINEBEFORE", (0, 0), (0, -1), 3, colors.HexColor(tone)),
                                  ("LEFTPADDING", (0, 0), (-1, -1), 10), ("TOPPADDING", (0, 0), (-1, -1), 8),
                                  ("BOTTOMPADDING", (0, 0), (-1, -1), 8)]))
        story += [KeepTogether(card), Spacer(1, 6)]

    story.append(Paragraph(f"Reviewer checks: {review['passed']} of {review['total']} passed "
                           f"(trust score {review['trust_score']}%)", h2))
    status = {"pass": "PASS", "fail": "FAIL", "warn": "WARN"}
    rows = [[Paragraph("<b>Result</b>", small), Paragraph("<b>Check</b>", small), Paragraph("<b>Detail</b>", small)]]
    rows += [[Paragraph(status[c["status"]], small), Paragraph(_txt(c["check"]), small), Paragraph(_txt(c["detail"]), small)]
             for c in review["checks"]]
    table = Table(rows, colWidths=[16 * mm, 55 * mm, width - 71 * mm], repeatRows=1)
    style = [("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(LIGHT)), ("VALIGN", (0, 0), (-1, -1), "TOP"),
             ("LINEBELOW", (0, 0), (-1, -1), 0.4, colors.HexColor("#E6E2DA"))]
    for r, c in enumerate(review["checks"], 1):
        tone = {"pass": "#1F8A5F", "fail": "#C2456B", "warn": "#B7791F"}[c["status"]]
        style.append(("TEXTCOLOR", (0, r), (0, r), colors.HexColor(tone)))
    table.setStyle(TableStyle(style))
    story.append(table)

    limits = quality.get("not_possible_analyses", {})
    if limits:
        story.append(Paragraph("Limits of this analysis", h2))
        for analysis, missing in limits.items():
            story.append(Paragraph(f"&bull; {_txt(analysis)} (needs {_txt(', '.join(missing))})", body))

    story += [Spacer(1, 14), Paragraph(
        "Every number in this report was calculated from the uploaded data and recalculated independently by the "
        "Reviewer Agent. Expected impacts are estimates based on the stated assumptions, not guaranteed outcomes.", small)]

    def footer(canvas, document):
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor(MUTED))
        canvas.drawString(18 * mm, 9 * mm, "AI Business Analyst  |  multi-agent analysis")
        canvas.drawRightString(A4[0] - 18 * mm, 9 * mm, f"Page {document.page}")

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return buffer.getvalue()


# ---------------------------------------------------------------- Excel

def build_excel_report(file_name, quality, sales, profit, review, clean=None):
    from openpyxl.chart import BarChart, Reference
    from openpyxl.styles import Alignment, Font, PatternFill

    buffer = io.BytesIO()
    summary = pd.DataFrame(_kpis(quality, sales, profit), columns=["Measure", "Value"])
    findings = pd.DataFrame({"Finding": sales["findings"] + profit["findings"]})
    recs = pd.DataFrame([{"Priority": r["priority"], "Area": r["area"], "Recommendation": r["title"],
                          "Action": r["action"], "Evidence": " | ".join(r["evidence"]),
                          "Expected impact": r["expected_impact"], "How to measure": r["how_to_measure"]}
                         for r in review["approved_recommendations"]])
    checks = pd.DataFrame([{"Result": c["status"].upper(), "Check": c["check"], "Detail": c["detail"]}
                           for c in review["checks"]])

    sheets = {"Summary": summary, "Findings": findings, "Recommendations": recs, "Reviewer checks": checks}
    for source in (sales.get("tables", {}), profit.get("tables", {})):
        for name, table in source.items():
            if isinstance(table, pd.DataFrame) and len(table):
                sheets[name.replace("_", " ").title()[:31]] = table
    if clean is not None:
        # Excel gets slow (and has a 1-million-row limit), so big data gets a sample sheet
        sheets["Clean data" if len(clean) <= EXCEL_ROW_CAP else "Clean data (sample)"] = clean.head(EXCEL_ROW_CAP)

    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        for name, table in sheets.items():
            table.to_excel(writer, sheet_name=name, index=False, startrow=2)
        header_fill = PatternFill("solid", fgColor="C0392B")
        for name, sheet in writer.sheets.items():
            sheet["A1"] = f"{name}  |  {file_name}"
            sheet["A1"].font = Font(bold=True, size=14, color="0A0A0A")
            for cell in sheet[3]:
                cell.fill, cell.font = header_fill, Font(bold=True, color="FFFFFF")
                cell.alignment = Alignment(vertical="center")
            for column in sheet.columns:
                letter = column[0].column_letter
                longest = max((len(str(c.value)) for c in column[2:52] if c.value is not None), default=8)
                sheet.column_dimensions[letter].width = min(max(longest + 2, 10), 60)
            sheet.freeze_panes = "A4"

        charts = _chart_images(sales, profit)
        if charts:
            from openpyxl.drawing.image import Image as XLImage
            sheet = writer.book.create_sheet("Charts", 1)
            sheet["A1"] = f"Charts  |  {file_name}"
            sheet["A1"].font = Font(bold=True, size=14, color="0A0A0A")
            row = 3
            for _, png, ratio in charts:
                picture = XLImage(io.BytesIO(png))
                picture.width, picture.height = 640, int(640 / ratio)
                sheet.add_image(picture, f"A{row}")
                row += picture.height // 20 + 2

        if "Monthly Sales" in writer.sheets:
            sheet = writer.sheets["Monthly Sales"]
            rows = len(sheets["Monthly Sales"])
            for row in sheet.iter_rows(min_row=4, max_row=rows + 3, max_col=1):
                row[0].number_format = "mmm yyyy"
            chart = BarChart()
            chart.title, chart.height, chart.width, chart.legend = "Monthly sales", 9, 22, None
            chart.add_data(Reference(sheet, min_col=2, min_row=3, max_row=rows + 3), titles_from_data=True)
            chart.set_categories(Reference(sheet, min_col=1, min_row=4, max_row=rows + 3))
            chart.series[0].graphicalProperties.solidFill = "C0392B"
            sheet.add_chart(chart, "E3")
    return buffer.getvalue()