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

COMPANY_FOOTER = "InnnoVibe Mobility India Pvt Ltd | Gitam VDA, Rushikonda, Visakhapatnam, AP - 530045 | Contact@innovibemobility.com | +91-9014336878"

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
    c.rect(0, height - 2.1*cm, width, 2.1*cm, fill=1, stroke=0)

    if os.path.exists(LOGO_PATH):
        c.drawImage(LOGO_PATH, 1.2*cm, height - 2.0*cm, width=3.0*cm, height=1.6*cm, preserveAspectRatio=True, mask='auto')

    c.setFillColor(white)
    c.setFont("Helvetica-Bold", 16)
    c.drawCentredString(width/2 + 1.0*cm, height - 1.1*cm, "InnoVibe Care.EV")

    c.setFont("Helvetica", 9)
    c.drawCentredString(width/2 + 1.0*cm, height - 1.5*cm, "Your EV, Our Expert Care")

    c.setFont("Helvetica-Bold", 11)
    c.drawCentredString(width/2 + 1.0*cm, height - 1.85*cm, "EV Diagnostic Report")

    c.setFont("Helvetica-Bold", 9)
    c.drawRightString(width - 1.4*cm, height - 1.2*cm, f"Service ID: {service_id}")

def draw_footer(c, width, page_no, advisor_name):
    c.setFont("Helvetica", 8)
    now = datetime.now().strftime("%d-%m-%Y %H:%M")
    c.setFillColor(black)

    c.drawString(2*cm, 1.5*cm, f"Service Advisor: {advisor_name}")
    c.drawCentredString(width/2, 1.5*cm, f"Page {page_no}")
    c.drawRightString(width - 2*cm, 1.5*cm, f"Date & Time: {now}")

    c.setFont("Helvetica", 7)
    c.setFillColor(HexColor("#555555"))
    c.drawCentredString(width/2, 1.1*cm, COMPANY_FOOTER)
    c.setFillColor(black)

# ---------------- UI HELPERS ----------------

def section_title(c, x, y, text):
    c.setFillColor(black)
    c.setFont("Helvetica-Bold", 12)
    c.drawString(x, y, text)
    c.setFillColor(black)

def subsection_title(c, x, y, text):
    c.setFillColor(BLUE)
    c.setFont("Helvetica-Bold", 10)
    c.drawString(x, y, text)
    c.setFillColor(black)

# -------- FIXED DYNAMIC TABLE (LIGHT THIN BORDERS) --------

def draw_kv_table_dynamic(c, x, y, width, data, col_split=0.42, font_size=7.5):
    c.setFont("Helvetica", font_size)
    key_w = width * col_split
    val_w = width - key_w

    key_wrap = int(key_w / 6)
    val_wrap = int(val_w / 6)

    for i, (k, v) in enumerate(data):
        key_lines = textwrap.wrap(k, key_wrap)
        val_lines = textwrap.wrap(v, val_wrap) if v else [""]

        lines = max(len(key_lines), len(val_lines))
        row_h = max(0.7*cm, lines * 0.42*cm + 0.2*cm)

        if y < 2.8*cm:
            return y, True

        # Alternate row background
        if i % 2 == 0:
            c.setFillColor(LIGHT_BG)
            c.rect(x, y - row_h, width, row_h, fill=1, stroke=0)

        # Light thin borders
        c.setLineWidth(0.5)
        c.setStrokeColor(HexColor("#444444"))

        c.rect(x, y - row_h, width, row_h, fill=0, stroke=1)
        c.line(x + key_w, y, x + key_w, y - row_h)

        # Draw key
        c.setFillColor(black)
        c.setFont("Helvetica-Bold", font_size)
        ty = y - 0.45*cm
        for line in key_lines:
            c.drawString(x + 0.2*cm, ty, line)
            ty -= 0.42*cm

        # Draw value
        c.setFont("Helvetica", font_size)
        ty = y - 0.45*cm
        for line in val_lines:
            c.drawString(x + key_w + 0.2*cm, ty, line)
            ty -= 0.42*cm

        y -= row_h

    return y, False

# ---------------- MAIN PDF ----------------

def generate_pdf(row: dict):
    buffer = BytesIO()
    c = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4

    lookup = build_lookup(row)

    service_id = get_val(lookup, "Service_Request_ID")
    advisor_name = get_val(lookup, "Technician Name") or "N/A"

    page_no = 1

    # -------- PAGE 1 --------
    draw_header(c, width, height, service_id)
    y = height - 2.8*cm

    # ---- TWO COLUMN: CUSTOMER + VEHICLE ----
    section_title(c, 2*cm, y, "Customer Details")
    section_title(c, width/2 + 0.5*cm, y, "Vehicle Details")
    y -= 0.5*cm

    customer_fields = [
        "Customer Full Name","Customer Mobile Number","Alternate Mobile Number","Email ID",
        "Service Location / Area","City","Customer Type","Date of Service"
    ]

    vehicle_fields = [
        "Vehicle Registration Number","Vehicle Category","Vehicle Brand (OEM)","Vehicle Model",
        "Year of Purchase","Current ODO Reading (km)","Battery Chemistry Type","Vehicle Under Warranty"
    ]

    left_x = 2*cm
    right_x = width/2 + 0.5*cm
    col_width = (width - 5*cm) / 2

    y_left, _ = draw_kv_table_dynamic(c, left_x, y, col_width, [(k, get_val(lookup, k)) for k in customer_fields])
    y_right, _ = draw_kv_table_dynamic(c, right_x, y, col_width, [(k, get_val(lookup, k)) for k in vehicle_fields])

    y = min(y_left, y_right) - 0.6*cm

    # ---- DIAGNOSTIC REPORT ----
    section_title(c, 2*cm, y, "Diagnostic Report")
    y -= 0.6*cm

    page1_diag = [
        ("Usage & Charging Pattern", [
            "Nominal Battery Voltage (V)","Current Battery Voltage (V)","Battery Chemistry Type",
            "Battery SOC (%)","Battery SOH (%)","Battery Temperature Status","Battery Physical Condition",
            "Average Daily Usage (km/day)","Charging Frequency","Charging Type Used Mostly"
        ]),
        ("Powertrain & Electronics", [
            "Motor Performance","Controller Status","Throttle Response","Wiring Harness Condition"
        ]),
    ]

    for title, fields in page1_diag:
        subsection_title(c, 2*cm, y, title)
        y -= 0.4*cm
        y, _ = draw_kv_table_dynamic(c, 2*cm, y, width-4*cm, [(k, get_val(lookup, k)) for k in fields])
        y -= 0.3*cm

    draw_footer(c, width, page_no, advisor_name)

    # -------- PAGE 2 --------
    page_no += 1
    c.showPage()
    draw_header(c, width, height, service_id)
    y = height - 2.8*cm

    section_title(c, 2*cm, y, "Diagnostic Report (Continued)")
    y -= 0.6*cm

    page2_diag = [
        ("Mechanical & Wear Components", [
            "Brake Pads Condition","Front Tyre Condition","Rear Tyre Condition","Front Suspension","Rear Suspension"
        ]),
        ("Safety & Lighting", [
            "Headlamp Condition","Tail / Brake Light","Indicators","Mirrors"
        ]),
        ("Issue Identification", [
            "Customer Reported Issues","Issue Nature","When did the issue start","Vehicle Rideable Right Now",
            "Overall Vehicle Health","Recommended Service Category","Service Priority",
            "Is the issue Occasional or continuous","Any previous repair related to this issue",
            "Describe previous repair work"
        ]),
    ]

    for title, fields in page2_diag:
        subsection_title(c, 2*cm, y, title)
        y -= 0.4*cm
        y, _ = draw_kv_table_dynamic(c, 2*cm, y, width-4*cm, [(k, get_val(lookup, k)) for k in fields])
        y -= 0.4*cm

    draw_footer(c, width, page_no, advisor_name)

    c.save()
    buffer.seek(0)
    return buffer
