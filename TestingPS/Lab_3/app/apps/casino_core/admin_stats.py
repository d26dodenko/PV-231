import json
from decimal import Decimal
from io import BytesIO

from django.http import HttpResponse, JsonResponse
from django.db.models import Sum

from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas


def fmt_money(x):
    if x is None:
        return "0.00"
    if isinstance(x, Decimal):
        return f"{x:.2f}"
    try:
        return f"{Decimal(str(x)):.2f}"
    except Exception:
        return str(x)


def _json_safe(v):
    if isinstance(v, Decimal):
        return str(v)
    if isinstance(v, list):
        return [_json_safe(i) for i in v]
    if isinstance(v, dict):
        return {k: _json_safe(val) for k, val in v.items()}
    return v


def make_pdf_response(filename: str, title: str, columns: list[str], rows: list[list[str]]):
    buf = BytesIO()
    c = canvas.Canvas(buf, pagesize=landscape(A4))
    w, h = landscape(A4)

    x0 = 12 * mm
    y = h - 12 * mm
    c.setFont("Helvetica-Bold", 14)
    c.drawString(x0, y, title)

    y -= 10 * mm
    c.setFont("Helvetica", 9)

    col_w = (w - 2 * x0) / max(1, len(columns))

    def draw_row(vals, y_pos, bold=False):
        c.setFont("Helvetica-Bold" if bold else "Helvetica", 9)
        for i, v in enumerate(vals):
            c.drawString(x0 + i * col_w + 2, y_pos, str(v)[:60])

    draw_row(columns, y, bold=True)
    y -= 6 * mm

    for r in rows:
        if y < 15 * mm:
            c.showPage()
            y = h - 12 * mm
            c.setFont("Helvetica", 9)
            draw_row(columns, y, bold=True)
            y -= 6 * mm
        draw_row(r, y, bold=False)
        y -= 5 * mm

    c.showPage()
    c.save()

    pdf = buf.getvalue()
    resp = HttpResponse(pdf, content_type="application/pdf")
    resp["Content-Disposition"] = f'attachment; filename="{filename}"'
    return resp


def make_json_response(filename: str, title: str, columns: list[str], rows: list[list[str]]):
    payload = {
        "title": title,
        "columns": columns,
        "rows": rows,
    }
    data = json.dumps(_json_safe(payload), ensure_ascii=False, indent=2).encode("utf-8")
    resp = HttpResponse(data, content_type="application/json; charset=utf-8")
    resp["Content-Disposition"] = f'attachment; filename="{filename}"'
    return resp


def _sum(qs):
    return qs.aggregate(s=Sum("amount"))["s"] or Decimal("0.00")
