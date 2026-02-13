from fastapi import FastAPI
from fastapi.responses import StreamingResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sheets_reader import read_sheet
from pdf_generator3 import generate_pdf
from whatsapp_sender import send_whatsapp_pdf
import os

app = FastAPI(title="InnoVibe Phase-1 EV Diagnostics API")

# ---------------- CONFIG ----------------

# Folder to store generated PDFs
PDF_CACHE_DIR = "storage/pdfs"
os.makedirs(PDF_CACHE_DIR, exist_ok=True)

# Serve storage folder publicly (for Twilio to download PDFs)
app.mount("/storage", StaticFiles(directory="storage"), name="storage")

# ⚠️ IMPORTANT: Change this every time Cloudflare gives you a new URL
BASE_PUBLIC_URL = "https://marsh-pointing-december-stat.trycloudflare.com"


# ---------------- HOME ----------------
@app.get("/")
def home():
    return {"Project": "InnoVibe Phase-1 EV Diagnostics API Running"}


# ---------------- RAW DATA API ----------------
@app.get("/api/raw-data")
def get_raw_data():
    data = read_sheet("RAW_FORM_DATA")

    if not data or len(data) < 2:
        return {"error": "No data found in RAW_FORM_DATA"}

    headers = data[0]
    rows = data[1:]

    records = []
    for r in rows:
        row_dict = dict(zip(headers, r))
        records.append(row_dict)

    return records


# ---------------- FIND RECORD BY SERVICE ID ----------------
def get_record_by_service_id(service_request_id: str):
    raw_data = get_raw_data()

    if isinstance(raw_data, dict) and "error" in raw_data:
        return None

    record = next(
        (
            r for r in raw_data
            if str(r.get("Service_Request_ID", "")).strip() == service_request_id.strip()
        ),
        None
    )

    return record


# ---------------- GENERATE PDF (DOWNLOAD) ----------------
@app.get("/api/generate-pdf/{service_request_id}")
def generate_report(service_request_id: str):
    record = get_record_by_service_id(service_request_id)

    if not record:
        return JSONResponse(
            status_code=404,
            content={"error": "Service Request ID not found"}
        )

    pdf_file = generate_pdf(record)

    return StreamingResponse(
        pdf_file,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f"attachment; filename={service_request_id}_Diagnostic_Report.pdf"
        }
    )


# ---------------- GENERATE + CACHE + SEND WHATSAPP ----------------
@app.post("/api/send-whatsapp/{service_request_id}")
def generate_and_send_whatsapp(service_request_id: str):
    record = get_record_by_service_id(service_request_id)

    if not record:
        return JSONResponse(
            status_code=404,
            content={"error": "Service Request ID not found"}
        )

    # 1️⃣ Generate PDF in memory
    pdf_buffer = generate_pdf(record)

    # 2️⃣ Save PDF to disk (publicly accessible)
    pdf_path = os.path.join(PDF_CACHE_DIR, f"{service_request_id}.pdf")
    with open(pdf_path, "wb") as f:
        f.write(pdf_buffer.getvalue())

    # 3️⃣ Public URL for Twilio to fetch the PDF
    pdf_url = f"{BASE_PUBLIC_URL}/storage/pdfs/{service_request_id}.pdf"

    # 4️⃣ Get numbers from sheet
    customer_number = str(record.get("Customer Mobile Number", "")).strip()
    technician_number = str(record.get("Technician Mobile Number", "")).strip()

    sent = {}

    # 5️⃣ Send to Customer
    if customer_number:
        send_whatsapp_pdf(
            customer_number,
            "Your EV Diagnostic Report from Care.EV",
            pdf_url
        )
        sent["customer"] = customer_number

    # 6️⃣ Send to Technician
    if technician_number:
        send_whatsapp_pdf(
            technician_number,
            "EV Diagnostic Report (Technician Copy)",
            pdf_url
        )
        sent["technician"] = technician_number

    return {
        "status": "success",
        "service_id": service_request_id,
        "pdf_url": pdf_url,
        "sent_to": sent
    }
