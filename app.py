from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse, StreamingResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware

from sheets_reader import read_sheet
from pdf_generator3 import generate_pdf
from whatsapp_sender import send_whatsapp_pdf
from auth import authenticate, change_password

import os

app = FastAPI(
    title="InnoVibe EV Diagnostics",
    docs_url=None,
    redoc_url=None,
    openapi_url=None
)

# Session middleware (for login)
app.add_middleware(SessionMiddleware, secret_key="SUPER_SECRET_CHANGE_THIS")

# Static + Templates
app.mount("/static", StaticFiles(directory="static"), name="static")
app.mount("/storage", StaticFiles(directory="storage"), name="storage")
templates = Jinja2Templates(directory="templates")

PDF_CACHE_DIR = "storage/pdfs"
os.makedirs(PDF_CACHE_DIR, exist_ok=True)

BASE_PUBLIC_URL = "https://design-fitness-avatar-reproduce.trycloudflare.com"

# ---------------- AUTH HELPERS ----------------
def require_login(request: Request):
    if not request.session.get("user"):
        return False
    return True

# ---------------- LOGIN PAGE ----------------
@app.get("/", response_class=HTMLResponse)
def login_page(request: Request):
    if request.session.get("user"):
        return RedirectResponse("/dashboard", status_code=302)
    return templates.TemplateResponse("login.html", {"request": request, "error": ""})

# ---------------- LOGIN SUBMIT ----------------
@app.post("/login", response_class=HTMLResponse)
def login_submit(request: Request, username: str = Form(...), password: str = Form(...)):
    if authenticate(username, password):
        request.session["user"] = username
        return RedirectResponse("/dashboard", status_code=302)
    return templates.TemplateResponse("login.html", {"request": request, "error": "❌ Invalid credentials"})

# ---------------- LOGOUT ----------------
@app.get("/logout")
def logout(request: Request):
    request.session.clear()
    return RedirectResponse("/", status_code=302)

# ---------------- DASHBOARD ----------------
@app.get("/dashboard", response_class=HTMLResponse)
def dashboard(request: Request):
    if not require_login(request):
        return RedirectResponse("/", status_code=302)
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

# ---------------- PREVIEW PDF ----------------
@app.get("/api/preview-pdf/{service_id}")
def api_preview_pdf(service_id: str, request: Request):
    if not require_login(request):
        return RedirectResponse("/", status_code=302)

    record = get_record_by_service_id(service_id)
    if not record:
        return JSONResponse(status_code=404, content={"error": "Service ID not found"})

    pdf_file = generate_pdf(record)
    return StreamingResponse(pdf_file, media_type="application/pdf")

# ---------------- DOWNLOAD PDF ----------------
@app.get("/api/download-pdf/{service_id}")
def api_download_pdf(service_id: str, request: Request):
    if not require_login(request):
        return RedirectResponse("/", status_code=302)

    record = get_record_by_service_id(service_id)
    if not record:
        return JSONResponse(status_code=404, content={"error": "Service ID not found"})

    pdf_file = generate_pdf(record)
    return StreamingResponse(
        pdf_file,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{service_id}.pdf"'}
    )

# ---------------- SEND WHATSAPP ----------------
@app.post("/api/send-whatsapp/{service_id}")
def api_send_whatsapp(service_id: str, request: Request):
    if not require_login(request):
        return JSONResponse(status_code=401, content={"error": "Not logged in"})

    record = get_record_by_service_id(service_id)
    if not record:
        return JSONResponse(status_code=404, content={"error": "Service ID not found"})

    pdf_buffer = generate_pdf(record)
    pdf_path = os.path.join(PDF_CACHE_DIR, f"{service_id}.pdf")

    with open(pdf_path, "wb") as f:
        f.write(pdf_buffer.getvalue())

    pdf_url = f"{BASE_PUBLIC_URL}/storage/pdfs/{service_id}.pdf"

    customer_number = str(record.get("Customer Mobile Number", "")).strip()
    technician_number = str(record.get("Technician Mobile Number", "")).strip()

    if customer_number:
        send_whatsapp_pdf(customer_number, "Your EV Diagnostic Report from Care.EV", pdf_url)

    if technician_number:
        send_whatsapp_pdf(technician_number, "EV Diagnostic Report (Technician Copy)", pdf_url)

    return {"status": "sent"}
