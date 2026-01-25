from fastapi import FastAPI
from fastapi.responses import StreamingResponse
from sheets_reader import read_sheet
from diagnostics_engine import derive_diagnostics
from excel_exporter import export_excel_in_memory

app = FastAPI()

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
    records = [dict(zip(headers, r)) for r in rows]

    return records

# ---------------- DERIVED DIAGNOSTICS API ----------------
@app.get("/api/derived-diagnostics")
def get_diagnostics():
    data = read_sheet("RAW_FORM_DATA")

    if not data or len(data) < 2:
        return {"error": "No data found"}

    headers = data[0]
    rows = data[1:]
    records = [dict(zip(headers, r)) for r in rows]

    diagnostics = [derive_diagnostics(r) for r in records]
    return diagnostics

# ---------------- EXPORT EXCEL (BROWSER DOWNLOAD ONLY) ----------------
@app.get("/api/export-excel")
def export_excel():
    raw = get_raw_data()
    diag = get_diagnostics()

    # Handle error case
    if isinstance(raw, dict) and "error" in raw:
        return raw

    # Create Excel in memory
    excel_file = export_excel_in_memory(raw, diag)

    return StreamingResponse(
        excel_file,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": "attachment; filename=InnoVibe_EV_Report.xlsx"
        }
    )
