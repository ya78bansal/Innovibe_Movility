import base64
import hashlib
import io
import json
import os
import secrets
import string
from datetime import datetime

import pyotp
import qrcode


TWO_FA_FILE = "storage/user_2fa.json"
ISSUER_NAME = "InnoVibe Care.EV"


def _now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def _ensure_store():
    os.makedirs(os.path.dirname(TWO_FA_FILE), exist_ok=True)
    if not os.path.exists(TWO_FA_FILE):
        with open(TWO_FA_FILE, "w", encoding="utf-8") as f:
            json.dump({}, f, indent=2)


def load_2fa_store():
    if not os.path.exists(TWO_FA_FILE):
        return {}
    try:
        with open(TWO_FA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, dict) else {}
    except json.JSONDecodeError:
        return {}


def save_2fa_store(data):
    _ensure_store()
    with open(TWO_FA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def get_user_2fa(user_key):
    return load_2fa_store().get(str(user_key), {})


def is_2fa_enabled(user_key):
    return bool(get_user_2fa(user_key).get("is_enabled"))


def generate_secret():
    return pyotp.random_base32()


def provisioning_uri(secret, account_name):
    return pyotp.TOTP(secret).provisioning_uri(
        name=account_name,
        issuer_name=ISSUER_NAME,
    )


def qr_code_data_uri(secret, account_name):
    img = qrcode.make(provisioning_uri(secret, account_name))
    buffer = io.BytesIO()
    img.save(buffer, format="PNG")
    encoded = base64.b64encode(buffer.getvalue()).decode("ascii")
    return f"data:image/png;base64,{encoded}"


def verify_totp(secret, otp):
    if not secret or not otp:
        return False
    otp = str(otp).strip().replace(" ", "")
    if len(otp) != 6 or not otp.isdigit():
        return False
    return pyotp.TOTP(secret).verify(otp, valid_window=1)


def _hash_code(code):
    clean = normalize_recovery_code(code)
    return hashlib.sha256(clean.encode("utf-8")).hexdigest()


def normalize_recovery_code(code):
    return str(code or "").strip().upper().replace(" ", "")


def generate_recovery_codes(count=8):
    alphabet = string.ascii_uppercase + string.digits
    codes = []
    for _ in range(count):
        left = "".join(secrets.choice(alphabet) for _ in range(4))
        right = "".join(secrets.choice(alphabet) for _ in range(4))
        codes.append(f"{left}-{right}")
    return codes


def _hash_recovery_codes(codes):
    return [
        {
            "hash": _hash_code(code),
            "used": False,
            "used_at": None,
        }
        for code in codes
    ]


def enable_2fa(user_key, secret, recovery_codes):
    data = load_2fa_store()
    key = str(user_key)
    existing = data.get(key, {})
    created_at = existing.get("created_at") or _now()
    data[key] = {
        "secret": secret,
        "is_enabled": True,
        "recovery_codes": _hash_recovery_codes(recovery_codes),
        "created_at": created_at,
        "updated_at": _now(),
    }
    save_2fa_store(data)


def disable_2fa(user_key):
    data = load_2fa_store()
    key = str(user_key)
    existing = data.get(key, {})
    data[key] = {
        "secret": "",
        "is_enabled": False,
        "recovery_codes": [],
        "created_at": existing.get("created_at") or _now(),
        "updated_at": _now(),
    }
    save_2fa_store(data)


def consume_recovery_code(user_key, code):
    data = load_2fa_store()
    record = data.get(str(user_key))
    if not record or not record.get("is_enabled"):
        return False

    code_hash = _hash_code(code)
    for item in record.get("recovery_codes", []):
        if item.get("hash") == code_hash and not item.get("used"):
            item["used"] = True
            item["used_at"] = _now()
            record["updated_at"] = _now()
            save_2fa_store(data)
            return True
    return False


def remaining_recovery_codes(user_key):
    record = get_user_2fa(user_key)
    return len([c for c in record.get("recovery_codes", []) if not c.get("used")])
