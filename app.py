from fastapi import FastAPI
from sheets_reader import read_sheet
from diagnostics_engine import derive_diagnostics
from excel_exporter import export_excel

app = FastAPI()

@app.get("/")
def home():
    return {"Project": "InnoVibe Phase-1 EV Diagnostics API"}

@app.get("/api/raw-data")
def get_raw_data():
    data = read_sheet("RAW_FORM_DATA")
    headers = data[0]
    rows = data[1:]
    return [dict(zip(headers, r)) for r in rows]

@app.get("/api/derived-diagnostics")
def get_diagnostics():
    data = read_sheet("RAW_FORM_DATA")
    headers = data[0]
    rows = data[1:]
    records = [dict(zip(headers, r)) for r in rows]

    diagnostics = [derive_diagnostics(r) for r in records]
    return diagnostics

@app.get("/api/export-excel")
def export_all():
    raw = get_raw_data()
    diag = get_diagnostics()
    export_excel(raw, diag)
    return {"status": "Excel exported"}
