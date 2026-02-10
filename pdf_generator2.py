from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib.units import cm
from reportlab.lib.colors import HexColor, black, white
from reportlab.lib.utils import ImageReader
from io import BytesIO
import re
import os
import textwrap
from datetime import datetime

# ---------------- PATHS ----------------

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOGO_PATH = os.path.join(BASE_DIR, "static", "logo.png")

# ---------------- COLORS ----------------

PRIMARY = HexColor("#0B4F7C")
ACCENT = HexColor("#39B54A")
TEXT_GRAY = HexColor("#444444")
LIGHT_LINE = HexColor("#DDDDDD")

COMPANY_FOOTER = "Care.EV | InnoVibe Mobility Pvt. Ltd. | Visakhapatnam, AP | support@care.ev"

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

def get_logo():
    if os.path.exists(LOGO_PATH):
        try:
            return ImageReader(LOGO_PATH)
        except Exception as e:
            print("❌ Logo load error:", e)
            return None
    else:
        print("❌ Logo not found at:", LOGO_PATH)
        return None

# ---------------- HEADER / FOOTER ----------------

def draw_header(c, width, height, service_id):
    # Header bar
    c.setFillColor(PRIMARY)
    c.rect(0, height - 2.8*cm, width, 2.8*cm, fill=1, stroke=0)

    # Logo
    logo = get_logo()
    if logo:
        c.drawImage(
            logo,
            1.5*cm,
            height - 2.4*cm,
            width=3.8*cm,
            height=2.0*cm,
            preserveAspectRatio=True,
            mask='auto'
        )

    # Title
    c.setFillColor(white)
    c.setFont("Helvetica-Bold", 22)
    c.drawCentredString(width/2 + 1.5*cm, height - 1.2*cm, "Care.EV")

    c.setFont("Helvetica", 12)
    c.drawCentredString(width/2 + 1.5*cm, height - 1.9*cm, "Your EV, Our Expert Care")

    c.setFont("Helvetica-Bold", 13)
    c.drawCentredString(width/2 + 1.5*cm, height - 2.4*cm, "EV Diagnostic Report")

    # Service ID
    c.setFont("Helvetica-Bold", 11)
    c.drawRightString(width - 1.8*cm, height - 1.4*cm, f"Service ID: {service_id}")

def draw_footer(c, width, page_no, advisor_name):
    c.setStrokeColor(LIGHT_LINE)
    c.setLineWidth(1)
    c.line(2*cm, 2.2*cm, width-2*cm, 2.2*cm)

    today = datetime.now().strftime("%d-%m-%Y")

    c.setFont("Helvetica", 10)
    c.setFillColor(TEXT_GRAY)
    c.drawString(2*cm, 1.7*cm, f"Service Advisor: {advisor_name}")
    c.drawCentredString(width/2, 1.7*cm, f"Page {page_no}")
    c.drawRightString(width-2*cm, 1.7*cm, f"Date: {today}")

    c.setFont("Helvetica", 9)
    c.drawCentredString(width/2, 1.2*cm, COMPANY_FOOTER)

# ---------------- UI HELPERS ----------------

def section_title(c, x, y, text):
    c.setFont("Helvetica-Bold", 15)
    c.setFillColor(PRIMARY)
    c.drawString(x, y, text)
    c.setLineWidth(2)
    c.setStrokeColor(ACCENT)
    c.line(x, y-0.25*cm, x+14*cm, y-0.25*cm)
    c.setFillColor(black)

def draw_field_block(c, x, y, width, label, value):
    c.setFont("Helvetica-Bold", 11)
    c.setFillColor(TEXT_GRAY)
    c.drawString(x, y, label)

    c.setFont("Helvetica", 12)
    wrapped = textwrap.wrap(value, 90) if value else [""]
    ty = y - 0.5*cm
    for line in wrapped:
        c.drawString(x, ty, line)
        ty -= 0.5*cm

    height_used = 0.5*cm + max(1, len(wrapped)) * 0.5*cm + 0.3*cm
    return y - height_used

def draw_two_col_block(c, x, y, width, left_label, left_val, right_label, right_val):
    col_w = (width - 1*cm) / 2

    y1 = draw_field_block(c, x, y, col_w, left_label, left_val)
    y2 = draw_field_block(c, x + col_w + 1*cm, y, col_w, right_label, right_val)

    return min(y1, y2) - 0.3*cm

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
    y -= 1.0*cm

    customer_pairs = [
        ("Customer Full Name", "Mobile Number"),
        ("Alternate Mobile Number", "Email ID"),
        ("Service Location / Area", "City"),
        ("Customer Type", ""),
    ]

    for left, right in customer_pairs:
        if y < 4*cm:
            draw_footer(c, width, page_no, advisor_name)
            page_no += 1
            c.showPage()
            draw_header(c, width, height, service_id)
            y = height - 3*cm

        if right:
            y = draw_two_col_block(
                c, 2*cm, y, width-4*cm,
                left, get_val(lookup, left),
                right, get_val(lookup, right)
            )
        else:
            y = draw_field_block(c, 2*cm, y, width-4*cm, left, get_val(lookup, left)) - 0.4*cm

    # Vehicle Details
    y -= 0.8*cm
    section_title(c, 2*cm, y, "Vehicle Details")
    y -= 1.0*cm

    vehicle_pairs = [
        ("Vehicle Registration Number", "Vehicle Type"),
        ("Vehicle Brand (OEM)", "Vehicle Model"),
        ("Year of Purchase", "Present ODO Meter Reading (in KM)"),
        ("Battery Type", "Vehicle Under Warranty?"),
        ("Insurer Name", "Insurance Expiry Date"),
    ]

    for left, right in vehicle_pairs:
        if y < 4*cm:
            draw_footer(c, width, page_no, advisor_name)
            page_no += 1
            c.showPage()
            draw_header(c, width, height, service_id)
            y = height - 3*cm

        y = draw_two_col_block(
            c, 2*cm, y, width-4*cm,
            left, get_val(lookup, left),
            right, get_val(lookup, right)
        )

    draw_footer(c, width, page_no, advisor_name)

    # -------- PAGE 2+ DIAGNOSTICS --------
    # ... [KEEP ALL YOUR IMPORTS, COLORS, UTILS, HEADER, FOOTER, CUSTOMER, VEHICLE CODE EXACTLY SAME ABOVE]

    # -------- PAGE 2+ DIAGNOSTICS --------
    page_no += 1
    c.showPage()
    draw_header(c, width, height, service_id)

    # More space below header
    y = height - 4.2*cm

    section_title(c, 2*cm, y, "Diagnostic Report")
    y -= 1.4*cm

    sections = [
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

    for title, fields in sections:
        # ---- Calculate space needed for this whole section ----
        estimated_height = 1.2*cm + len(fields) * 1.4*cm

        if y - estimated_height < 4*cm:
            draw_footer(c, width, page_no, advisor_name)
            page_no += 1
            c.showPage()
            draw_header(c, width, height, service_id)
            y = height - 4.0*cm

        # Section title
        c.setFont("Helvetica-Bold", 15)
        c.setFillColor(PRIMARY)
        c.drawString(2*cm, y, title)
        y -= 1.0*cm

        # Fields
        for f in fields:
            if y < 4*cm:
                draw_footer(c, width, page_no, advisor_name)
                page_no += 1
                c.showPage()
                draw_header(c, width, height, service_id)
                y = height - 4.0*cm

            y = draw_field_block(
                c,
                2.2*cm,
                y,
                width-4.4*cm,
                f,
                get_val(lookup, f)
            ) - 0.6*cm  # extra spacing between fields

        # Extra space after each section
        y -= 0.8*cm

    draw_footer(c, width, page_no, advisor_name)

    c.save()
    buffer.seek(0)
    return buffer
