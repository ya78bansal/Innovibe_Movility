from fastapi import APIRouter, Form, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates

from services.totp_service import (
    consume_recovery_code,
    disable_2fa,
    enable_2fa,
    generate_recovery_codes,
    generate_secret,
    get_user_2fa,
    is_2fa_enabled,
    qr_code_data_uri,
    remaining_recovery_codes,
    verify_totp,
)


router = APIRouter(prefix="/security", tags=["security"])
templates = Jinja2Templates(directory="templates")


def require_login(request: Request):
    return bool(request.session.get("user"))


def current_user_key(request: Request):
    return (
        request.session.get("user_id")
        or request.session.get("email")
        or request.session.get("user")
    )


def current_account_name(request: Request):
    return request.session.get("email") or request.session.get("user") or "user"


def dashboard_redirect_for_permissions(permissions):
    if "dashboard" in permissions or "reports" in permissions:
        return "/dashboard"
    if permissions:
        return f"/dashboard/?tab={permissions[0]}"
    return "/dashboard"


def finish_pending_login(request: Request):
    pending = request.session.get("pending_2fa")
    if not pending:
        return None

    request.session.clear()
    request.session["user"] = pending.get("user")
    request.session["email"] = pending.get("email")
    request.session["role"] = pending.get("role")
    request.session["permissions"] = pending.get("permissions", [])
    if pending.get("user_id"):
        request.session["user_id"] = pending.get("user_id")
    request.session["user_name"] = pending.get("user_name") or pending.get("user")
    return dashboard_redirect_for_permissions(request.session["permissions"])


@router.get("/settings", response_class=HTMLResponse)
def security_settings(request: Request, msg: str = "", error: str = ""):
    if not require_login(request):
        return RedirectResponse("/", status_code=302)

    user_key = current_user_key(request)
    record = get_user_2fa(user_key)
    return templates.TemplateResponse(
        "security/settings.html",
        {
            "request": request,
            "enabled": bool(record.get("is_enabled")),
            "remaining_codes": remaining_recovery_codes(user_key),
            "msg": msg,
            "error": error,
            "user": {
                "name": request.session.get("user_name") or request.session.get("user", "User"),
                "email": request.session.get("email", ""),
            },
        },
    )


@router.get("/2fa/setup", response_class=HTMLResponse)
def setup_2fa(request: Request, error: str = ""):
    if not require_login(request):
        return RedirectResponse("/", status_code=302)

    secret = generate_secret()
    request.session["pending_2fa_secret"] = secret
    account_name = current_account_name(request)
    return templates.TemplateResponse(
        "security/setup_2fa.html",
        {
            "request": request,
            "secret": secret,
            "qr_code": qr_code_data_uri(secret, account_name),
            "error": error,
            "user": {
                "name": request.session.get("user_name") or request.session.get("user", "User"),
                "email": request.session.get("email", ""),
            },
        },
    )


@router.post("/2fa/verify-setup", response_class=HTMLResponse)
def verify_setup(request: Request, otp: str = Form(...)):
    if not require_login(request):
        return RedirectResponse("/", status_code=302)

    secret = request.session.get("pending_2fa_secret")
    if not verify_totp(secret, otp):
        account_name = current_account_name(request)
        return templates.TemplateResponse(
            "security/setup_2fa.html",
            {
                "request": request,
                "secret": secret,
                "qr_code": qr_code_data_uri(secret, account_name) if secret else "",
                "error": "Invalid OTP. Please try again.",
                "user": {
                    "name": request.session.get("user_name") or request.session.get("user", "User"),
                    "email": request.session.get("email", ""),
                },
            },
        )

    recovery_codes = generate_recovery_codes()
    enable_2fa(current_user_key(request), secret, recovery_codes)
    request.session.pop("pending_2fa_secret", None)
    return templates.TemplateResponse(
        "security/recovery_codes.html",
        {
            "request": request,
            "codes": recovery_codes,
            "user": {
                "name": request.session.get("user_name") or request.session.get("user", "User"),
                "email": request.session.get("email", ""),
            },
        },
    )


@router.post("/2fa/disable", response_class=HTMLResponse)
def disable_2fa_route(request: Request, otp: str = Form(...)):
    if not require_login(request):
        return RedirectResponse("/", status_code=302)

    user_key = current_user_key(request)
    record = get_user_2fa(user_key)
    if not record.get("is_enabled"):
        return RedirectResponse("/security/settings?msg=2FA is already disabled", status_code=302)

    if not verify_totp(record.get("secret"), otp):
        return RedirectResponse("/security/settings?error=Invalid OTP. 2FA was not disabled.", status_code=302)

    disable_2fa(user_key)
    return RedirectResponse("/security/settings?msg=2FA disabled successfully", status_code=302)


@router.get("/2fa/login", response_class=HTMLResponse)
def login_2fa_page(request: Request, error: str = ""):
    pending = request.session.get("pending_2fa")
    if not pending:
        return RedirectResponse("/", status_code=302)

    return templates.TemplateResponse(
        "security/login_2fa.html",
        {
            "request": request,
            "error": error,
            "attempts_left": max(0, 5 - int(request.session.get("pending_2fa_attempts", 0))),
            "user": {
                "name": pending.get("user_name") or pending.get("user", "User"),
                "email": pending.get("email", ""),
            },
        },
    )


@router.post("/2fa/login-verify", response_class=HTMLResponse)
def login_2fa_verify(
    request: Request,
    otp: str = Form(""),
    recovery_code: str = Form(""),
):
    pending = request.session.get("pending_2fa")
    if not pending:
        return RedirectResponse("/", status_code=302)

    attempts = int(request.session.get("pending_2fa_attempts", 0))
    if attempts >= 5:
        request.session.clear()
        return templates.TemplateResponse(
            "login.html",
            {"request": request, "error": "Too many 2FA attempts. Please login again."},
        )

    user_key = pending.get("user_key")
    record = get_user_2fa(user_key)
    ok = False

    if recovery_code:
        ok = consume_recovery_code(user_key, recovery_code)
    else:
        ok = verify_totp(record.get("secret"), otp)

    if ok:
        redirect_to = finish_pending_login(request)
        return RedirectResponse(redirect_to or "/dashboard", status_code=302)

    request.session["pending_2fa_attempts"] = attempts + 1
    return templates.TemplateResponse(
        "security/login_2fa.html",
        {
            "request": request,
            "error": "Invalid OTP or recovery code. Please try again.",
            "attempts_left": max(0, 5 - int(request.session.get("pending_2fa_attempts", 0))),
            "user": {
                "name": pending.get("user_name") or pending.get("user", "User"),
                "email": pending.get("email", ""),
            },
        },
    )


@router.post("/2fa/recovery-codes", response_class=HTMLResponse)
def regenerate_recovery_codes(request: Request, otp: str = Form(...)):
    if not require_login(request):
        return RedirectResponse("/", status_code=302)

    user_key = current_user_key(request)
    record = get_user_2fa(user_key)
    if not record.get("is_enabled"):
        return RedirectResponse("/security/settings?error=Enable 2FA before generating recovery codes.", status_code=302)

    if not verify_totp(record.get("secret"), otp):
        return RedirectResponse("/security/settings?error=Invalid OTP. Recovery codes were not regenerated.", status_code=302)

    recovery_codes = generate_recovery_codes()
    enable_2fa(user_key, record.get("secret"), recovery_codes)
    return templates.TemplateResponse(
        "security/recovery_codes.html",
        {
            "request": request,
            "codes": recovery_codes,
            "user": {
                "name": request.session.get("user_name") or request.session.get("user", "User"),
                "email": request.session.get("email", ""),
            },
        },
    )
