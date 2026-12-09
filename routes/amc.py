import hashlib
import os
import smtplib
from datetime import date, datetime
from email.message import EmailMessage

from dotenv import load_dotenv
from fastapi import APIRouter, Request
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from services.amc_email import REQUIRED_ENV, missing_email_config, send_amc_activation_email
from services.amc_management_service import (
    build_activation_update,
    get_amc_request,
    load_amc_requests,
    plan_amount,
    plan_display,
    process_requests_for_display,
)
from services.amc_pdf import generate_amc_receipt_pdf
from services.whatsapp_service import send_text_message


load_dotenv()

router = APIRouter(tags=["amc"])
templates = Jinja2Templates(directory="templates")


def require_login(request: Request):
    return bool(request.session.get("user"))


def activation_message(amc_request):
    plan = plan_display(amc_request.get("plan"))
    amount = amc_request.get("amount_paid") or plan_amount(amc_request.get("plan"))
    return (
        "🎉 *Your AMC Plan is Now Active!*\n\n"
        f"Dear {amc_request.get('customer_name')},\n\n"
        "Your AMC plan has been successfully activated.\n\n"
        "📋 *Plan Details:*\n"
        f"• Plan: {plan} AMC\n"
        f"• Amount Paid: {amount}\n"
        f"• Activation Date: {amc_request.get('activation_date')}\n"
        f"• Valid Till: {amc_request.get('valid_till')}\n\n"
        "For any service requests or support, contact us anytime.\n\n"
        "Thank you for choosing InnoVibe Care.EV! 🚗⚡"
    )


def parse_amount(value):
    digits = "".join(ch for ch in str(value or "") if ch.isdigit())
    return int(digits) if digits else 0


def month_key(dt):
    return dt.strftime("%Y-%m")


def month_label(dt):
    return dt.strftime("%b %Y")


def previous_month(dt):
    if dt.month == 1:
        return dt.replace(year=dt.year - 1, month=12)
    return dt.replace(month=dt.month - 1)


def normalize_phone(value):
    digits = "".join(ch for ch in str(value or "") if ch.isdigit())
    if digits.startswith("91") and len(digits) > 10:
        digits = digits[2:]
    return digits[-10:]


@router.get("/test-email")
def test_email():
    values = {key: os.getenv(key, "") for key in REQUIRED_ENV}
    masked_values = values.copy()
    if masked_values.get("SMTP_PASSWORD"):
        masked_values["SMTP_PASSWORD"] = masked_values["SMTP_PASSWORD"][:3] + "***"

    print("SMTP env values:", masked_values)

    missing = missing_email_config()
    if missing:
        return {
            "success": False,
            "error": "Missing email config: " + ", ".join(missing),
            "smtp": masked_values,
        }

    try:
        msg = EmailMessage()
        msg["Subject"] = "InnoVibe SMTP Test"
        msg["From"] = values["SMTP_FROM_EMAIL"]
        msg["To"] = values["SMTP_USER"]
        msg.set_content("SMTP test email from InnoVibe Care.EV.")

        use_tls = os.getenv("SMTP_USE_TLS", "true").lower() != "false"
        with smtplib.SMTP(values["SMTP_HOST"], int(values["SMTP_PORT"]), timeout=30) as smtp:
            if use_tls:
                smtp.starttls()
            smtp.login(values["SMTP_USER"], values["SMTP_PASSWORD"])
            smtp.send_message(msg)

        return {"success": True, "message": "Test email sent", "smtp": masked_values}
    except Exception as exc:
        return {"success": False, "error": str(exc), "smtp": masked_values}


@router.get("/dashboard", response_class=HTMLResponse)
def amc_dashboard(request: Request):
    if not require_login(request):
        return RedirectResponse("/", status_code=302)

    return templates.TemplateResponse(
        "amc/dashboard.html",
        {
            "request": request,
            "amc_requests": process_requests_for_display(),
            "user": {
                "name": request.session.get("user_name") or request.session.get("user", "Admin"),
                "email": request.session.get("email", "admin@innovibe.com"),
            },
        },
    )


@router.get("/analytics", response_class=HTMLResponse)
def amc_analytics(request: Request):
    if not require_login(request):
        return RedirectResponse("/", status_code=302)

    requests = load_amc_requests()
    display_requests = process_requests_for_display()
    status_counts = {"active": 0, "pending_verification": 0, "expired": 0}
    total_revenue = 0

    now = datetime.now().replace(day=1)
    month_dates = []
    cursor = now
    for _ in range(6):
        month_dates.append(cursor)
        cursor = previous_month(cursor)
    month_dates.reverse()
    monthly_revenue = {month_label(dt): 0 for dt in month_dates}
    month_lookup = {month_key(dt): month_label(dt) for dt in month_dates}

    for item in requests:
        status = str(item.get("status") or "").lower()
        if status in status_counts:
            status_counts[status] += 1

        if status != "active":
            continue

        amount = parse_amount(item.get("amount_paid"))
        total_revenue += amount

        date_value = item.get("activation_date") or item.get("updated_at") or item.get("created_at") or ""
        try:
            revenue_date = datetime.strptime(str(date_value)[:10], "%Y-%m-%d")
        except ValueError:
            continue

        label = month_lookup.get(month_key(revenue_date))
        if label:
            monthly_revenue[label] += amount

    return templates.TemplateResponse(
        "amc/analytics.html",
        {
            "request": request,
            "total_revenue": total_revenue,
            "total_active": status_counts["active"],
            "total_pending": status_counts["pending_verification"],
            "total_expired": status_counts["expired"],
            "monthly_revenue": monthly_revenue,
            "all_requests": display_requests,
            "user": {
                "name": request.session.get("user_name") or request.session.get("user", "Admin"),
                "email": request.session.get("email", "admin@innovibe.com"),
            },
        },
    )


@router.get("/payu-webhook-test")
async def payu_webhook_test():
    return {"status": "webhook endpoint is alive", "url": "/amc/payu-webhook"}


@router.api_route("/payu-webhook", methods=["GET", "POST"])
async def payu_webhook(request: Request):
    print("🔔 PayU webhook hit!")
    print(f"Method: {request.method}")
    try:
        try:
            form_data = await request.form()
            data = dict(form_data)
        except Exception:
            data = await request.json()
        print(f"📦 Raw data: {data}")

        salt = os.getenv("PAYU_MERCHANT_SALT")

        hash_string = (
            f"{data.get('key')}|{data.get('txnid')}|{data.get('amount')}|"
            f"{data.get('productinfo')}|{data.get('firstname')}|{data.get('email')}|"
            f"||||||||||||{salt}"
        )
        computed_hash = hashlib.sha512(hash_string.encode()).hexdigest()

        if computed_hash != data.get("hash"):
            return {"status": "hash_mismatch"}

        status = data.get("status")
        phone = data.get("udf1", "").replace("+91", "").replace(" ", "")
        print(f"📞 PayU udf1 phone: {phone}")

        if status == "success":
            normalized_phone = normalize_phone(phone)
            print(f"📞 Normalized PayU phone: {normalized_phone}")
            pending_request = None
            amc_requests = load_amc_requests()
            print(f"📁 AMC stored phones: {[item.get('phone') for item in amc_requests]}")
            for item in reversed(amc_requests):
                item_phone = normalize_phone(item.get("phone"))
                item_status = str(item.get("status") or "").lower()
                print(
                    f"🔎 Checking AMC request {item.get('request_id')}: "
                    f"stored_phone={item.get('phone')}, normalized={item_phone}, status={item_status}"
                )
                if item_phone == normalized_phone and item_status != "active":
                    pending_request = item
                    break

            if not pending_request:
                print("❌ No matching pending AMC request found for PayU phone")
                return {"status": "request_not_found"}

            amc_request, error = build_activation_update(
                request_id=pending_request.get("request_id"),
                customer_name=pending_request.get("customer_name") or data.get("firstname", ""),
                mobile=pending_request.get("phone") or phone,
                email=pending_request.get("email") or data.get("email", ""),
            )
            if error:
                print(f"❌ AMC activation failed: {error}")
                return {"status": "activation_failed", "error": error}

            pdf_path = generate_amc_receipt_pdf(amc_request)
            amount = amc_request.get("amount_paid") or data.get("amount")
            activation_text = (
                "🎉 *Your AMC Plan is Now Active!*\n\n"
                f"Dear {amc_request.get('customer_name')},\n\n"
                "Your payment was successful and your AMC plan is now active.\n\n"
                "📋 *Plan Details:*\n"
                f"• Plan: {amc_request.get('plan')}\n"
                f"• Amount Paid: ₹{parse_amount(amount)}\n"
                f"• Activation Date: {date.today().strftime('%Y-%m-%d')}\n"
                f"• Valid Till: {amc_request.get('valid_till')}\n\n"
                "Thank you for choosing InnoVibe Care.EV! 🚗⚡"
            )

            send_text_message(amc_request.get("phone"), activation_text)
            send_amc_activation_email(amc_request, pdf_path)
            print(f"✅ AMC auto activated for request {amc_request.get('request_id')}")

        return {"status": "ok"}

    except Exception as e:
        print(f"❌ PayU webhook error: {e}")
        import traceback
        traceback.print_exc()
        return {"status": "error"}


@router.post("/api/requests/{request_id}/activate")
async def activate_amc_request(request_id: str, request: Request):
    if not require_login(request):
        return JSONResponse(status_code=401, content={"success": False, "error": "Not authenticated"})

    body = await request.json()
    amc_request, error = build_activation_update(
        request_id=request_id,
        customer_name=body.get("customer_name", ""),
        mobile=body.get("mobile", ""),
        email=body.get("email", ""),
    )
    if error:
        return JSONResponse(status_code=400, content={"success": False, "error": error})

    pdf_path = generate_amc_receipt_pdf(amc_request)

    whatsapp_sent = False
    whatsapp_error = ""
    try:
        send_text_message(amc_request.get("phone"), activation_message(amc_request))
        whatsapp_sent = True
    except Exception as exc:
        whatsapp_error = str(exc)

    email_result = {"sent": False, "error": ""}
    try:
        email_result = send_amc_activation_email(amc_request, pdf_path)
    except Exception as exc:
        email_result = {"sent": False, "error": str(exc)}

    warnings = []
    if not whatsapp_sent:
        warnings.append("WhatsApp failed: " + whatsapp_error)
    if not email_result.get("sent"):
        warnings.append("Email not sent: " + email_result.get("error", "Unknown error"))

    return {
        "success": True,
        "message": "AMC activated successfully",
        "receipt_number": amc_request.get("receipt_number"),
        "warnings": warnings,
    }


@router.get("/receipt/{request_id}", response_class=HTMLResponse)
def receipt_page(request_id: str, request: Request):
    if not require_login(request):
        return RedirectResponse("/", status_code=302)

    amc_request = get_amc_request(request_id)
    if not amc_request:
        return RedirectResponse("/amc/dashboard", status_code=302)

    return templates.TemplateResponse(
        "amc/receipt.html",
        {
            "request": request,
            "amc": amc_request,
        },
    )


@router.get("/receipt/{request_id}/view")
def view_receipt(request_id: str, request: Request):
    if not require_login(request):
        return RedirectResponse("/", status_code=302)

    amc_request = get_amc_request(request_id)
    pdf_path = amc_request.get("receipt_path") if amc_request else ""
    if not pdf_path or not os.path.exists(pdf_path):
        return JSONResponse(status_code=404, content={"error": "Receipt not found"})

    return FileResponse(pdf_path, media_type="application/pdf")


@router.get("/receipt/{request_id}/download")
def download_receipt(request_id: str, request: Request):
    if not require_login(request):
        return RedirectResponse("/", status_code=302)

    amc_request = get_amc_request(request_id)
    pdf_path = amc_request.get("receipt_path") if amc_request else ""
    if not pdf_path or not os.path.exists(pdf_path):
        return JSONResponse(status_code=404, content={"error": "Receipt not found"})

    return FileResponse(
        pdf_path,
        media_type="application/pdf",
        filename=os.path.basename(pdf_path),
        headers={"Content-Disposition": f'attachment; filename="{os.path.basename(pdf_path)}"'},
    )
