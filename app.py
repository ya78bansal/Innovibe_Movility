import os
import json
import hashlib
from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse, StreamingResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.middleware.sessions import SessionMiddleware
from routes.webhook_routes import router as webhook_router
from routes.booking_routes import router as booking_router
from routes.chat_routes import router as chat_router
from routes.user_routes import router as user_router
from routes.security import router as security_router
from routes.amc import router as amc_router

from status_store import mark_sent, get_stats
from sheets_reader import read_sheet
from whatsapp_sender import send_whatsapp_pdf
from auth import authenticate, change_password, load_users, save_users
from pdf_generator4 import generate_pdf
from dotenv import load_dotenv
from services.totp_service import get_user_2fa, is_2fa_enabled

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
app.include_router(chat_router)
app.include_router(user_router)
app.include_router(security_router)
app.include_router(amc_router, prefix="/amc")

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


def dashboard_redirect_for_permissions(permissions):
    if "dashboard" in permissions or "reports" in permissions:
        return "/dashboard"
    if permissions:
        return f"/dashboard/?tab={permissions[0]}"
    return "/dashboard"


def get_enabled_2fa_key(*keys):
    for key in keys:
        if key and get_user_2fa(key).get("is_enabled"):
            return key
    return None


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
    username = username.strip()
    password = password.strip()

    users_file = "storage/users.json"
    if os.path.exists(users_file):
        with open(users_file, "r", encoding="utf-8") as f:
            users = json.load(f)

        pw_hash = hashlib.sha256(password.encode()).hexdigest()
        matched = next(
            (
                u for u in users
                if u.get("email") == username.lower()
                and u.get("password_hash") == pw_hash
                and u.get("status") == "active"
            ),
            None
        )

        if matched:
            two_fa_key = get_enabled_2fa_key(
                matched.get("id"),
                matched.get("email"),
                matched.get("name"),
            )
            if two_fa_key:
                request.session.clear()
                request.session["pending_2fa"] = {
                    "user_key": two_fa_key,
                    "user": matched["name"],
                    "email": matched["email"],
                    "role": matched["role"],
                    "permissions": matched["permissions"],
                    "user_id": matched["id"],
                    "user_name": matched["name"],
                }
                request.session["pending_2fa_attempts"] = 0
                return RedirectResponse("/security/2fa/login", status_code=302)

            request.session["user"] = matched["name"]
            request.session["email"] = matched["email"]
            request.session["role"] = matched["role"]
            request.session["permissions"] = matched["permissions"]
            request.session["user_id"] = matched["id"]
            request.session["user_name"] = matched["name"]
            return RedirectResponse(
                dashboard_redirect_for_permissions(matched["permissions"]),
                status_code=302
            )

    if authenticate(username, password):
        admin_user = load_users().get(username, {})
        admin_display_name = admin_user.get("name") or "Admin"

        if is_2fa_enabled(username):
            request.session.clear()
            request.session["pending_2fa"] = {
                "user_key": username,
                "user": username,
                "email": username,
                "role": "admin",
                "permissions": [
                    "dashboard",
                    "bookings",
                    "technicians",
                    "campaign",
                    "reports",
                    "users",
                ],
                "user_name": admin_display_name,
            }
            request.session["pending_2fa_attempts"] = 0
            return RedirectResponse("/security/2fa/login", status_code=302)

        request.session["user"] = username
        request.session["email"] = username
        request.session["role"] = "admin"
        request.session["permissions"] = [
            "dashboard",
            "bookings",
            "technicians",
            "campaign",
            "reports",
            "users",
        ]
        request.session["user_name"] = admin_display_name
        return RedirectResponse(
            dashboard_redirect_for_permissions(request.session["permissions"]),
            status_code=302
        )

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
async def update_profile(request: Request):
    try:
        if not require_login(request):
            return JSONResponse(status_code=401, content={"error": "Not authenticated"})

        session = request.session
        current_email = session.get("email", "")
        body = await request.json()
        new_name = body.get("name", "").strip()
        new_phone = body.get("phone", "").strip()
        users_file = "storage/users.json"

        if os.path.exists(users_file):
            with open(users_file, "r", encoding="utf-8") as f:
                users = json.load(f)

            updated = False
            for u in users:
                if u.get("email") == current_email:
                    if new_name:
                        u["name"] = new_name
                    if new_phone:
                        u["phone"] = new_phone
                    updated = True
                    break

            if updated:
                with open(users_file, "w", encoding="utf-8") as f:
                    json.dump(users, f, indent=2, ensure_ascii=False)
                if new_name:
                    session["user"] = new_name
                    session["user_name"] = new_name
                return {"success": True}

            if new_name:
                session["user"] = new_name
                session["user_name"] = new_name
            return {"success": True}

        return {"success": True}
    except Exception as e:
        return {"success": False, "error": str(e)}


@app.post("/api/profile/change-password")
async def change_profile_password(request: Request):
    try:
        if not require_login(request):
            return JSONResponse(status_code=401, content={"error": "Not authenticated"})

        session = request.session
        current_email = session.get("email", "")
        body = await request.json()
        old_password = body.get("old_password", "")
        new_password = body.get("new_password", "")

        if not old_password or not new_password:
            return {"success": False, "error": "All fields required"}

        if len(new_password) < 6:
            return {
                "success": False,
                "error": "New password must be at least 6 characters",
            }

        old_hash = hashlib.sha256(old_password.encode()).hexdigest()
        new_hash = hashlib.sha256(new_password.encode()).hexdigest()
        users_file = "storage/users.json"

        if os.path.exists(users_file):
            with open(users_file, "r", encoding="utf-8") as f:
                users = json.load(f)

            for u in users:
                if u.get("email") == current_email:
                    if u.get("password_hash") == old_hash:
                        u["password_hash"] = new_hash
                        with open(users_file, "w", encoding="utf-8") as f:
                            json.dump(users, f, indent=2, ensure_ascii=False)
                        return {"success": True}
                    return {
                        "success": False,
                        "error": "Current password is incorrect",
                    }

        admin_pass = os.getenv("ADMIN_PASSWORD", "admin123")
        if old_password == admin_pass:
            return {
                "success": True,
                "message": "For main admin, change password in .env file",
            }

        return {"success": False, "error": "User not found in system"}
    except Exception as e:
        return {"success": False, "error": str(e)}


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
