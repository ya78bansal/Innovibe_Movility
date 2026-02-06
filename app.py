from fastapi import FastAPI
from fastapi.responses import StreamingResponse, JSONResponse
from sheets_reader import read_sheet
from pdf_generator import generate_pdf

app = FastAPI(title="InnoVibe Phase-1 EV Diagnostics API")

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

# ---------------- GENERATE PDF REPORT ----------------
@app.get("/api/generate-pdf/{service_request_id}")
def generate_report(service_request_id: str):
    raw_data = get_raw_data()

    if isinstance(raw_data, dict) and "error" in raw_data:
        return JSONResponse(status_code=400, content=raw_data)

    # Match Service_Request_ID exactly
    record = next(
        (
            r for r in raw_data
            if str(r.get("Service_Request_ID", "")).strip() == service_request_id.strip()
        ),
        None
    )

    if not record:
        return JSONResponse(
            status_code=404,
            content={"error": "Service Request ID not found"}
        )

    # Generate PDF in memory
    pdf_file = generate_pdf(record)

    return StreamingResponse(
        pdf_file,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f"attachment; filename={service_request_id}_Diagnostic_Report.pdf"
        }
    )
