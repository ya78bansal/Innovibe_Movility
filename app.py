import os
from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse, StreamingResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware
from routes.webhook_routes import router as webhook_router
from routes.booking_routes import router as booking_router

from status_store import mark_sent, get_stats
from sheets_reader import read_sheet
from whatsapp_sender import send_whatsapp_pdf
from auth import authenticate, change_password, load_users, save_users
from pdf_generator4 import generate_pdf
from dotenv import load_dotenv

load_dotenv()



SESSION_SECRET = os.getenv("SESSION_SECRET", "fallback_secret_change_this")

app = FastAPI(
    title="InnoVibe EV Diagnostics",
    docs_url=None,
    redoc_url=None,
    openapi_url=None
)
app.include_router(webhook_router)
app.include_router(booking_router)

# ---------------- SESSION ----------------


app.add_middleware(SessionMiddleware, secret_key=SESSION_SECRET)

# ---------------- STATIC FILES ----------------
app.mount("/static", StaticFiles(directory="static"), name="static")
app.mount("/storage", StaticFiles(directory="storage"), name="storage")

templates = Jinja2Templates(directory="templates")

PDF_CACHE_DIR = "storage/pdfs"
os.makedirs(PDF_CACHE_DIR, exist_ok=True)


# ---------------- AUTH ----------------
def require_login(request: Request):
    return bool(request.session.get("user"))


# ---------------- LOGIN ----------------
@app.get("/", response_class=HTMLResponse)
def login_page(request: Request):
    if request.session.get("user"):
        return RedirectResponse("/dashboard", status_code=302)

    return templates.TemplateResponse(
        "login.html",
        {"request": request, "error": ""}
    )


@app.post("/login", response_class=HTMLResponse)
def login_submit(request: Request, username: str = Form(...), password: str = Form(...)):

    if authenticate(username, password):
        request.session["user"] = username
        return RedirectResponse("/dashboard", status_code=302)

    return templates.TemplateResponse(
        "login.html",
        {"request": request, "error": "❌ Invalid credentials"}
    )


@app.get("/logout")
def logout(request: Request):
    request.session.clear()
    return RedirectResponse("/", status_code=302)


# ---------------- DASHBOARD (MOVED TO routes/dashboard.py) ----------------
# Old dashboard route - now handled by routes/dashboard.py router
# @app.get("/dashboard", response_class=HTMLResponse)
# def dashboard(request: Request):
#     if not require_login(request):
#         return RedirectResponse("/", status_code=302)
#     return templates.TemplateResponse("dashboard.html", {"request": request})


# ---------------- GOOGLE SHEETS DATA ----------------
def get_raw_data():

    data = read_sheet("RAW_FORM_DATA")

    if not data or len(data) < 2:
        return []

    headers = data[0]
    rows = data[1:]

    return [dict(zip(headers, r)) for r in rows]


def get_record_by_service_id(service_request_id: str):

    records = get_raw_data()

    search_id = str(service_request_id).strip().lower()

    for r in records:
        sheet_id = str(r.get("Service_Request_ID", "")).strip().lower()

        # ✅ Exact match
        if sheet_id == search_id:
            return r

        # ✅ Ends with match (INV-EV-00011 → 11 / 00011)
        if sheet_id.endswith(search_id):
            return r

        # ✅ Remove prefix and compare numbers
        if "inv-ev-" in sheet_id:
            number_part = sheet_id.replace("inv-ev-", "")
            if number_part.endswith(search_id):
                return r

    return None


def get_phone(record: dict, possible_keys: list):

    for key in possible_keys:

        val = str(record.get(key, "")).strip()

        if val:
            return val

    return ""


# ---------------- PREVIEW PDF ----------------
@app.get("/api/preview-pdf/{service_id}")
def api_preview_pdf(service_id: str, request: Request):

    if not require_login(request):
        return RedirectResponse("/", status_code=302)

    record = get_record_by_service_id(service_id)

    if not record:
        return JSONResponse(
            status_code=404,
            content={"error": "Service ID not found"}
        )

    pdf_file = generate_pdf(record)

    return StreamingResponse(pdf_file, media_type="application/pdf")


# ---------------- DOWNLOAD PDF ----------------
@app.get("/api/download-pdf/{service_id}")
def api_download_pdf(service_id: str, request: Request):

    if not require_login(request):
        return RedirectResponse("/", status_code=302)

    record = get_record_by_service_id(service_id)

    if not record:
        return JSONResponse(
            status_code=404,
            content={"error": "Service ID not found"}
        )

    pdf_file = generate_pdf(record)

    return StreamingResponse(
        pdf_file,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{service_id}.pdf"'}
    )


# ---------------- SEND WHATSAPP ----------------
@app.get("/api/send-whatsapp/{service_id}")
@app.post("/api/send-whatsapp/{service_id}")
def api_send_whatsapp(service_id: str):
    # ❌ NO LOGIN REQUIRED FOR AUTOMATION

    record = get_record_by_service_id(service_id)

    if not record:
        return JSONResponse(
            status_code=404,
            content={"error": "Service ID not found"}
        )

    pdf_buffer = generate_pdf(record)

    pdf_path = os.path.join(PDF_CACHE_DIR, f"{service_id}.pdf")

    with open(pdf_path, "wb") as f:
        f.write(pdf_buffer.getvalue())

    customer_number = get_phone(record, [
        "Customer Mobile Number",
        "Customer Phone",
        "Customer Phone Number",
        "Mobile Number"
    ])

    technician_number = get_phone(record, [
        "Technician Mobile Number",
        "Technician Phone",
        "Technician Phone Number",
        "Tech Mobile Number"
    ])

    customer_name = str(record.get("Customer Full Name", "Customer"))
    technician_name = str(record.get("Technician Name", "Technician"))

    sent_customer = False
    sent_technician = False

    # ✅ Send to customer
    if customer_number:
        send_whatsapp_pdf(
            customer_number,
            customer_name,
            service_id,
            pdf_path
        )
        sent_customer = True

    # ✅ Send to technician
    if technician_number:
        send_whatsapp_pdf(
            technician_number,
            technician_name,
            service_id,
            pdf_path
        )
        sent_technician = True

    mark_sent(service_id, sent_customer, sent_technician)

    return {
        "status": "sent",
        "service_id": service_id,
        "sent_customer": sent_customer,
        "sent_technician": sent_technician
    }

# ---------------- STATS ----------------
@app.get("/api/stats")
def api_stats(request: Request):

    if not require_login(request):
        return JSONResponse(status_code=401, content={"error": "Not logged in"})

    return get_stats()


# ---------------- SETTINGS ----------------
@app.get("/settings", response_class=HTMLResponse)
def settings_page(request: Request):

    if not require_login(request):
        return RedirectResponse("/", status_code=302)

    username = request.session["user"]

    # Load actual user data from users.json
    users = load_users()
    user_data = users.get(username, {})

    # Get actual name or fallback to username
    display_name = user_data.get("name", username)
    email = user_data.get("email", f"{username}@innovibe.com")
    phone = user_data.get("phone", "")

    return templates.TemplateResponse(
        "settings.html",
        {
            "request": request,
            "msg": "",
            "user": {
                "name": display_name,
                "email": email,
                "phone": phone,
                "username": username
            }
        }
    )


@app.post("/settings", response_class=HTMLResponse)
def settings_submit(request: Request, old_password: str = Form(...), new_password: str = Form(...)):

    if not require_login(request):
        return RedirectResponse("/", status_code=302)

    username = request.session["user"]

    ok = change_password(username, old_password, new_password)

    msg = "Password changed successfully" if ok else "Old password is wrong"

    # Load actual user data for display
    users = load_users()
    user_data = users.get(username, {})
    display_name = user_data.get("name", username)
    email = user_data.get("email", f"{username}@innovibe.com")
    phone = user_data.get("phone", "")

    return templates.TemplateResponse(
        "settings.html",
        {
            "request": request,
            "msg": msg,
            "user": {
                "name": display_name,
                "email": email,
                "phone": phone,
                "username": username
            }
        }
    )


# ---------------- PROFILE UPDATE API ----------------
@app.post("/api/profile/update")
def update_profile(request: Request, display_name: str = Form(...), phone: str = Form(...)):

    if not require_login(request):
        return JSONResponse(status_code=401, content={"error": "Not authenticated"})

    username = request.session["user"]

    # Load users and update current user
    users = load_users()
    if username not in users:
        return JSONResponse(status_code=404, content={"error": "User not found"})

    # Update user data
    users[username]["name"] = display_name
    users[username]["phone"] = phone

    # Save back to file
    save_users(users)

    return {"success": True, "message": "Profile updated successfully"}


# ---------------- NEW DASHBOARD ROUTERS ----------------
from routes.dashboard import router as dashboard_router
app.include_router(dashboard_router)

from routes.vendor_dashboard import router as vendor_dashboard_router
app.include_router(vendor_dashboard_router)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app:app",
        host="0.0.0.0",
        port=8000,
        reload=False
    )