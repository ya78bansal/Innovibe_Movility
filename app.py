from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse, StreamingResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from sheets_reader import read_sheet
from pdf_generator3 import generate_pdf
from whatsapp_sender import send_whatsapp_pdf

import os

app = FastAPI(
    title="InnoVibe EV Diagnostics",
    docs_url=None,        # Hide /docs
    redoc_url=None,       # Hide /redoc
    openapi_url=None      # Hide /openapi.json
)

# Static + Templates
app.mount("/static", StaticFiles(directory="static"), name="static")
app.mount("/storage", StaticFiles(directory="storage"), name="storage")
templates = Jinja2Templates(directory="templates")

PDF_CACHE_DIR = "storage/pdfs"
os.makedirs(PDF_CACHE_DIR, exist_ok=True)

# ⚠️ CHANGE THIS WHEN CLOUDFLARE URL CHANGES
BASE_PUBLIC_URL = "https://exotic-board-trust-attend.trycloudflare.com"

# ---------------- HOME (LOGIN) ----------------
@app.get("/", response_class=HTMLResponse)
def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})

# ---------------- DASHBOARD ----------------
@app.get("/dashboard", response_class=HTMLResponse)
def dashboard(request: Request):
    return templates.TemplateResponse("dashboard.html", {"request": request})

# ---------------- HELPERS ----------------
def get_raw_data():
    data = read_sheet("RAW_FORM_DATA")
    if not data or len(data) < 2:
        return []
    headers = data[0]
    rows = data[1:]
    return [dict(zip(headers, r)) for r in rows]

def get_record_by_service_id(service_request_id: str):
    records = get_raw_data()
    for r in records:
        if str(r.get("Service_Request_ID", "")).strip() == service_request_id.strip():
            return r
    return None

# ---------------- API: PREVIEW PDF (INLINE) ----------------
@app.get("/api/preview-pdf/{service_id}")
def api_preview_pdf(service_id: str):
    record = get_record_by_service_id(service_id)

    if not record:
        return JSONResponse(status_code=404, content={"error": "Service ID not found"})

    pdf_file = generate_pdf(record)

    return StreamingResponse(
        pdf_file,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'inline; filename="{service_id}_Diagnostic_Report.pdf"'
        }
    )

# ---------------- API: DOWNLOAD PDF ----------------
@app.get("/api/download-pdf/{service_id}")
def api_download_pdf(service_id: str):
    record = get_record_by_service_id(service_id)

    if not record:
        return JSONResponse(status_code=404, content={"error": "Service ID not found"})

    pdf_file = generate_pdf(record)

    return StreamingResponse(
        pdf_file,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{service_id}_Diagnostic_Report.pdf"'
        }
    )

# ---------------- API: SEND WHATSAPP ----------------
@app.post("/api/send-whatsapp/{service_id}")
def api_send_whatsapp(service_id: str):
    record = get_record_by_service_id(service_id)

    if not record:
        return JSONResponse(status_code=404, content={"error": "Service ID not found"})

    # Generate + cache PDF
    pdf_buffer = generate_pdf(record)
    pdf_path = os.path.join(PDF_CACHE_DIR, f"{service_id}.pdf")

    with open(pdf_path, "wb") as f:
        f.write(pdf_buffer.getvalue())

    # Public URL for Twilio
    pdf_url = f"{BASE_PUBLIC_URL}/storage/pdfs/{service_id}.pdf"

    customer_number = str(record.get("Customer Mobile Number", "")).strip()
    technician_number = str(record.get("Technician Mobile Number", "")).strip()

    sent = {}

    if customer_number:
        send_whatsapp_pdf(customer_number, "Your EV Diagnostic Report from Care.EV", pdf_url)
        sent["customer"] = customer_number

    if technician_number:
        send_whatsapp_pdf(technician_number, "EV Diagnostic Report (Technician Copy)", pdf_url)
        sent["technician"] = technician_number

    return {
        "status": "success",
        "service_id": service_id,
        "pdf_url": pdf_url,
        "sent_to": sent
    }
