import os
from datetime import datetime

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.pdfgen import canvas


BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOGO_PATH = os.path.join(BASE_DIR, "static", "logo.png")
FOOTER_TEXT = "InnoVibe Mobility India Pvt. Ltd."


def _draw_kv(c, x, y, label, value):
    c.setFont("Helvetica-Bold", 9)
    c.setFillColor(colors.HexColor("#4B5563"))
    c.drawString(x, y, label)
    c.setFont("Helvetica", 11)
    c.setFillColor(colors.black)
    c.drawString(x, y - 0.42 * cm, str(value or "-"))


def generate_amc_receipt_pdf(amc_request):
    path = amc_request["receipt_path"]
    os.makedirs(os.path.dirname(path), exist_ok=True)

    c = canvas.Canvas(path, pagesize=A4)
    width, height = A4

    green = colors.HexColor("#16A34A")
    dark = colors.HexColor("#111827")
    muted = colors.HexColor("#6B7280")
    light = colors.HexColor("#F3F4F6")

    c.setFillColor(dark)
    c.rect(0, height - 3.0 * cm, width, 3.0 * cm, fill=1, stroke=0)

    if os.path.exists(LOGO_PATH):
        c.drawImage(LOGO_PATH, 1.5 * cm, height - 2.45 * cm, width=2.2 * cm, height=1.5 * cm, preserveAspectRatio=True, mask="auto")

    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 20)
    c.drawString(4.1 * cm, height - 1.35 * cm, "InnoVibe Care.EV")
    c.setFont("Helvetica", 10)
    c.drawString(4.1 * cm, height - 1.85 * cm, "AMC Payment Receipt")

    c.setFont("Helvetica-Bold", 11)
    c.drawRightString(width - 1.5 * cm, height - 1.35 * cm, amc_request.get("receipt_number", ""))
    c.setFont("Helvetica", 9)
    c.drawRightString(width - 1.5 * cm, height - 1.85 * cm, datetime.now().strftime("%d %b %Y"))

    c.setFillColor(green)
    c.roundRect(width - 5.2 * cm, height - 4.3 * cm, 3.7 * cm, 1.1 * cm, 8, fill=1, stroke=0)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 16)
    c.drawCentredString(width - 3.35 * cm, height - 3.95 * cm, "PAID")

    y = height - 4.1 * cm
    c.setFillColor(dark)
    c.setFont("Helvetica-Bold", 16)
    c.drawString(1.5 * cm, y, "Customer Details")

    y -= 1.0 * cm
    _draw_kv(c, 1.5 * cm, y, "Customer Name", amc_request.get("customer_name"))
    _draw_kv(c, 10.5 * cm, y, "Mobile Number", amc_request.get("phone"))

    y -= 1.35 * cm
    _draw_kv(c, 1.5 * cm, y, "Email ID", amc_request.get("email"))
    _draw_kv(c, 10.5 * cm, y, "Payment Method", "Online (PayU)")

    y -= 1.45 * cm
    c.setFillColor(dark)
    c.setFont("Helvetica-Bold", 16)
    c.drawString(1.5 * cm, y, "Plan Details")

    y -= 0.75 * cm
    c.setFillColor(light)
    c.roundRect(1.5 * cm, y - 4.3 * cm, width - 3.0 * cm, 4.1 * cm, 10, fill=1, stroke=0)

    y -= 0.65 * cm
    _draw_kv(c, 2.0 * cm, y, "Plan", f"{amc_request.get('plan', '').replace('AMC ', '')} AMC")
    _draw_kv(c, 10.5 * cm, y, "Amount Paid", amc_request.get("amount_paid") or amc_request.get("price"))

    y -= 1.35 * cm
    _draw_kv(c, 2.0 * cm, y, "Activation Date", amc_request.get("activation_date"))
    _draw_kv(c, 10.5 * cm, y, "Valid Till Date", amc_request.get("valid_till"))

    y -= 1.35 * cm
    _draw_kv(c, 2.0 * cm, y, "Receipt Number", amc_request.get("receipt_number"))
    _draw_kv(c, 10.5 * cm, y, "Status", "PAID")

    c.setStrokeColor(green)
    c.setLineWidth(1)
    c.line(1.5 * cm, 3.0 * cm, width - 1.5 * cm, 3.0 * cm)

    c.setFillColor(muted)
    c.setFont("Helvetica", 9)
    c.drawCentredString(width / 2, 2.35 * cm, FOOTER_TEXT)
    c.drawCentredString(width / 2, 1.9 * cm, "Thank you for choosing InnoVibe Care.EV")

    c.save()
    return path
