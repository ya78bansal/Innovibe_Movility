from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import cm
from reportlab.lib.colors import HexColor, black, white
from io import BytesIO
import re
import os
import textwrap
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOGO_PATH = os.path.join(BASE_DIR, "static", "logo.png")

BLUE = HexColor("#0B4F7C")
GREEN = HexColor("#39B54A")
LIGHT_BG = HexColor("#F4FAF6")

COMPANY_FOOTER = "Care.EV | InnoVibe Mobility Pvt. Ltd. | 123, Tech Park Road, Visakhapatnam, AP | support@care.ev | +91-XXXXXXXXXX"

# ---------------- UTILS ----------------

def normalize(s: str):
    if not s:
        return ""
    s = s.lower()
    s = re.sub(r"[^a-z0-9]", "", s)
    return s

def build_lookup(row: dict):
    lookup = {}
    for k, v in row.items():
        lookup[normalize(k)] = v
    return lookup

def get_val(lookup: dict, key: str):
    return str(lookup.get(normalize(key), "")).strip()

# ---------------- HEADER / FOOTER ----------------

def draw_header(c, width, height, service_id):
    c.setFillColor(BLUE)
    c.rect(0, height - 2.6*cm, width, 2.6*cm, fill=1, stroke=0)

    if os.path.exists(LOGO_PATH):
        c.drawImage(LOGO_PATH, 1.2*cm, height - 2.2*cm, width=3.2*cm, height=1.8*cm, preserveAspectRatio=True, mask='auto')

    c.setFillColor(white)
    c.setFont("Helvetica-Bold", 18)
    c.drawCentredString(width/2 + 1.2*cm, height - 1.2*cm, "Care.EV")

    c.setFont("Helvetica", 10)
    c.drawCentredString(width/2 + 1.2*cm, height - 1.7*cm, "Your EV, Our Expert Care")

    c.setFont("Helvetica-Bold", 12)
    c.drawCentredString(width/2 + 1.2*cm, height - 2.1*cm, "EV Diagnostic Report")

    c.setFont("Helvetica-Bold", 10)
    c.drawRightString(width - 1.5*cm, height - 1.3*cm, f"Service ID: {service_id}")

def draw_footer(c, width, page_no, advisor_name):
    c.setFont("Helvetica", 9)
    today = datetime.now().strftime("%d-%m-%Y")
    c.setFillColor(black)

    # First line
    c.drawString(2*cm, 1.7*cm, f"Service Advisor: {advisor_name}")
    c.drawCentredString(width/2, 1.7*cm, f"Page {page_no}")
    c.drawRightString(width - 2*cm, 1.7*cm, f"Date: {today}")

    # Branding line
    c.setFont("Helvetica", 8)
    c.setFillColor(HexColor("#555555"))
    c.drawCentredString(width/2, 1.2*cm, COMPANY_FOOTER)
    c.setFillColor(black)

# ---------------- UI HELPERS ----------------

def section_title(c, x, y, text):
    c.setFillColor(GREEN)
    c.setFont("Helvetica-Bold", 13)
    c.drawString(x, y, text)
    c.setLineWidth(2)
    c.line(x, y-0.2*cm, x+10*cm, y-0.2*cm)
    c.setFillColor(black)

def subsection_title(c, x, y, text):
    c.setFillColor(BLUE)
    c.setFont("Helvetica-Bold", 11)
    c.drawString(x, y, text)
    c.setFillColor(black)

def draw_kv_table_dynamic(c, x, y, width, data, col_split=0.4, font_size=9):
    c.setFont("Helvetica", font_size)

    key_w = width * col_split

    for i, (k, v) in enumerate(data):
        key_lines = textwrap.wrap(k, 35)
        val_lines = textwrap.wrap(v, 55) if v else [""]

        lines = max(len(key_lines), len(val_lines))
        row_h = max(0.9*cm, lines * 0.45*cm + 0.3*cm)

        if y < 3*cm:
            return y, True

        if i % 2 == 0:
            c.setFillColor(LIGHT_BG)
            c.rect(x, y - row_h, width, row_h, fill=1, stroke=0)

        c.setStrokeColor(GREEN)
        c.rect(x, y - row_h, width, row_h, fill=0, stroke=1)
        c.line(x + key_w, y, x + key_w, y - row_h)

        c.setFillColor(black)
        c.setFont("Helvetica-Bold", font_size)
        ty = y - 0.5*cm
        for line in key_lines:
            c.drawString(x + 0.2*cm, ty, line)
            ty -= 0.45*cm

        c.setFont("Helvetica", font_size)
        ty = y - 0.5*cm
        for line in val_lines:
            c.drawString(x + key_w + 0.2*cm, ty, line)
            ty -= 0.45*cm

        y -= row_h

    return y, False

# ---------------- MAIN PDF ----------------

def generate_pdf(row: dict):
    buffer = BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4

    lookup = build_lookup(row)

    service_id = get_val(lookup, "Service_Request_ID")
    advisor_name = get_val(lookup, "Service Advisor Name") or "N/A"

    page_no = 1

    # -------- PAGE 1 --------
    draw_header(c, width, height, service_id)
    y = height - 3.4*cm

    section_title(c, 2*cm, y, "Customer Details")
    y -= 0.7*cm

    customer_fields = [
        "Customer Full Name","Mobile Number","Alternate Mobile Number","Email ID",
        "Service Location / Area","City","Customer Type"
    ]
    customer_data = [(k, get_val(lookup, k)) for k in customer_fields]
    y, _ = draw_kv_table_dynamic(c, 2*cm, y, width-4*cm, customer_data)

    y -= 0.8*cm
    section_title(c, 2*cm, y, "Vehicle Details")
    y -= 0.7*cm

    vehicle_fields = [
        "Vehicle Registration Number","Vehicle Type","Vehicle Brand (OEM)","Vehicle Model",
        "Year of Purchase","Present ODO Meter Reading (in KM)","Battery Type",
        "Insurer Name","Insurance Expiry Date","Vehicle Under Warranty?"
    ]
    vehicle_data = [(k, get_val(lookup, k)) for k in vehicle_fields]
    y, _ = draw_kv_table_dynamic(c, 2*cm, y, width-4*cm, vehicle_data)

    draw_footer(c, width, page_no, advisor_name)

    # -------- PAGE 2 --------
    page_no += 1
    c.showPage()
    draw_header(c, width, height, service_id)
    y = height - 3.4*cm

    section_title(c, 2*cm, y, "Diagnostic Report")
    y -= 1.0*cm

    sections_page_2 = [
        ("1) Usage & Charging Pattern", [
            "Battery Voltage Reading (V)",
            "Battery Health Status (SOC / SOH if available)",
            "Battery Physical Condition",
            "Motor Performance Status",
            "Controller Status",
            "Throttle Response",
            "Wiring Harness Condition",
            "Average Daily Usage (km/day)",
            "Charging Frequency",
            "Charging Type",
        ]),
        ("2) Issue Identification", [
            "Primary Issue(Select All That Apply)",
        ]),
        ("3) Mechanical & Wear Components", [
            "Brake Shoes / Pads Condition",
            "Front Tyre Wear Level",
            "Rear Tyre Wear Level",
            "Front Shock Absorber Status",
            "Rear Shock Absorber Status",
        ]),
    ]

    for title, fields in sections_page_2:
        subsection_title(c, 2*cm, y, title)
        y -= 0.6*cm
        data = [(k, get_val(lookup, k)) for k in fields]
        y, _ = draw_kv_table_dynamic(c, 2*cm, y, width-4*cm, data, font_size=9)
        y -= 0.6*cm

    draw_footer(c, width, page_no, advisor_name)

    # -------- PAGE 3 --------
    page_no += 1
    c.showPage()
    draw_header(c, width, height, service_id)
    y = height - 3.4*cm

    section_title(c, 2*cm, y, "Diagnostic Report (Continued)")
    y -= 1.0*cm

    sections_page_3 = [
        ("4) Body & Safety Components", [
            "Body Panels Condition",
            "Left Mirror Status",
            "Right Mirror Status",
            "Signal Lights / Indicators",
            "Headlight Condition",
            "Tail Light & Brake Light",
        ]),
        ("5) Technician Observations", [
            "Additional Issues Observed",
            "Recommended Service Type",
            "Priority Level",
            "When did the issue start?",
            "Is the issue intermittent or continuous?",
            "Is the vehicle currently rideable?",
            "Any previous repair related to this issue?",
            "Describe previous repair work",
        ]),
    ]

    for title, fields in sections_page_3:
        subsection_title(c, 2*cm, y, title)
        y -= 0.6*cm
        data = [(k, get_val(lookup, k)) for k in fields]
        y, _ = draw_kv_table_dynamic(c, 2*cm, y, width-4*cm, data, font_size=9)
        y -= 0.6*cm

    draw_footer(c, width, page_no, advisor_name)

    c.save()
    buffer.seek(0)
    return buffer
