# routes_reports.py

from fastapi import APIRouter, HTTPException
from sheets_reader import read_sheet
from pdf_generator3 import generate_pdf
from whatsapp_sender import send_whatsapp_pdf
import os

router = APIRouter()

PDF_STORAGE = os.path.join("storage", "pdfs")
os.makedirs(PDF_STORAGE, exist_ok=True)


def get_row_by_service_id(sheet_name: str, service_id: str):
    values = read_sheet(sheet_name)
    if not values:
        return None

    headers = values[0]
    rows = values[1:]

    for row in rows:
        row_dict = {headers[i]: row[i] if i < len(row) else "" for i in range(len(headers))}
        if str(row_dict.get("Service_Request_ID", "")).strip() == str(service_id).strip():
            return row_dict

    return None


@router.post("/send-report/{service_id}")
def send_report(service_id: str):
    row = get_row_by_service_id("Sheet1", service_id)
    if not row:
        raise HTTPException(status_code=404, detail="Service ID not found in sheet")

    # Generate PDF
    pdf_buffer = generate_pdf(row)

    pdf_path = os.path.join(PDF_STORAGE, f"{service_id}.pdf")
    with open(pdf_path, "wb") as f:
        f.write(pdf_buffer.getvalue())

    # URL to access PDF (must be publicly accessible in real deployment)
    pdf_url = f"http://localhost:8000/storage/pdfs/{service_id}.pdf"

    customer_number = row.get("Customer Mobile Number", "").strip()
    technician_number = row.get("Technician Mobile Number", "").strip()

    if customer_number:
        send_whatsapp_pdf(
            customer_number,
            "Your EV Diagnostic Report",
            pdf_url
        )

    if technician_number:
        send_whatsapp_pdf(
            technician_number,
            "EV Diagnostic Report (Technician Copy)",
            pdf_url
        )

    return {
        "status": "success",
        "service_id": service_id,
        "sent_to": {
            "customer": customer_number,
            "technician": technician_number
        }
    }
