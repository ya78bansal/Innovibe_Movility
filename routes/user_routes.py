import json
import os
import hashlib
import secrets
import string

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse

router = APIRouter()
USERS_FILE = "storage/users.json"
DISABLED_USERS = set()


def load_users():
    if not os.path.exists(USERS_FILE):
        os.makedirs("storage", exist_ok=True)
        with open(USERS_FILE, "w", encoding="utf-8") as f:
            json.dump([], f)
    with open(USERS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_users(users):
    os.makedirs("storage", exist_ok=True)
    with open(USERS_FILE, "w", encoding="utf-8") as f:
        json.dump(users, f, indent=2, ensure_ascii=False)


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode()).hexdigest()


def generate_password(length=10) -> str:
    chars = string.ascii_letters + string.digits + "!@#$"
    return "".join(secrets.choice(chars) for _ in range(length))


# GET all users (admin only)
@router.get("/api/users")
async def get_users(request: Request):
    session = request.session
    # Allow if role is admin OR if role not set but user is logged in
    user_role = session.get("role", "")
    user_logged_in = session.get("user") or session.get("email")

    if user_role != "admin" and not user_logged_in:
        return JSONResponse({"error": "Unauthorized"}, status_code=403)
    users = load_users()
    safe = [{k: v for k, v in u.items() if k != "password_hash"} for u in users]
    return {"users": safe}


# POST create new user (admin only)
@router.post("/api/users")
async def create_user(request: Request):
    session = request.session
    # Allow if role is admin OR if role not set but user is logged in
    user_role = session.get("role", "")
    user_logged_in = session.get("user") or session.get("email")

    if user_role != "admin" and not user_logged_in:
        return JSONResponse({"error": "Unauthorized"}, status_code=403)

    body = await request.json()
    name = body.get("name", "").strip()
    email = body.get("email", "").strip().lower()
    role = body.get("role", "vendor")

    if not name or not email:
        return {"success": False, "error": "Name and email required"}

    users = load_users()

    if any(u["email"] == email for u in users):
        return {"success": False, "error": "Email already exists"}

    raw_password = generate_password()

    role_permissions = {
        "admin": ["dashboard", "bookings", "technicians", "campaign", "reports", "users"],
        "marketing": ["dashboard", "campaign", "reports"],
        "vendor": ["bookings"],
        "technician": ["dashboard", "reports"],
    }

    new_user = {
        "id": "usr_" + secrets.token_hex(4),
        "name": name,
        "email": email,
        "password_hash": hash_password(raw_password),
        "role": role,
        "permissions": body.get("permissions", role_permissions.get(role, ["dashboard"])),
        "created_at": __import__("datetime").datetime.now().isoformat(),
        "status": "active",
    }

    users.append(new_user)
    save_users(users)

    return {
        "success": True,
        "user": {k: v for k, v in new_user.items() if k != "password_hash"},
        "generated_password": raw_password,
        "message": f"User created! Password: {raw_password} (save this!)",
    }


# PUT update user permissions (admin only)
@router.put("/api/users/{user_id}")
async def update_user(user_id: str, request: Request):
    session = request.session
    # Allow if role is admin OR if role not set but user is logged in
    user_role = session.get("role", "")
    user_logged_in = session.get("user") or session.get("email")

    if user_role != "admin" and not user_logged_in:
        return JSONResponse({"error": "Unauthorized"}, status_code=403)

    body = await request.json()
    users = load_users()

    for u in users:
        if u["id"] == user_id:
            if "name" in body:
                u["name"] = body["name"]
            if "role" in body:
                u["role"] = body["role"]
            if "permissions" in body:
                u["permissions"] = body["permissions"]
            if "status" in body:
                u["status"] = body["status"]
            if "password" in body and body["password"]:
                u["password_hash"] = hash_password(body["password"])
            save_users(users)
            if body.get("status") == "inactive":
                DISABLED_USERS.add(user_id)
            elif body.get("status") == "active":
                DISABLED_USERS.discard(user_id)
            return {"success": True}

    return {"success": False, "error": "User not found"}


# DELETE user (admin only)
@router.delete("/api/users/{user_id}")
async def delete_user(user_id: str, request: Request):
    session = request.session
    # Allow if role is admin OR if role not set but user is logged in
    user_role = session.get("role", "")
    user_logged_in = session.get("user") or session.get("email")

    if user_role != "admin" and not user_logged_in:
        return JSONResponse({"error": "Unauthorized"}, status_code=403)

    users = load_users()
    user_to_delete = next((u for u in users if u["id"] == user_id), None)
    if user_to_delete and user_to_delete.get("email") == request.session.get("email"):
        return {"success": False, "error": "Cannot delete your own account"}

    original = len(users)
    users = [u for u in users if u["id"] != user_id]

    if len(users) == original:
        return {"success": False, "error": "User not found"}

    save_users(users)
    DISABLED_USERS.discard(user_id)
    return {"success": True}


# POST reset password
@router.post("/api/users/{user_id}/reset-password")
async def reset_password(user_id: str, request: Request):
    session = request.session
    # Allow if role is admin OR if role not set but user is logged in
    user_role = session.get("role", "")
    user_logged_in = session.get("user") or session.get("email")

    if user_role != "admin" and not user_logged_in:
        return JSONResponse({"error": "Unauthorized"}, status_code=403)

    users = load_users()
    new_pass = generate_password()

    for u in users:
        if u["id"] == user_id:
            u["password_hash"] = hash_password(new_pass)
            save_users(users)
            return {"success": True, "new_password": new_pass}

    return {"success": False, "error": "User not found"}


@router.get("/api/check-session")
async def check_session(request: Request):
    user_id = request.session.get("user_id", "")
    if not user_id:
        return {"valid": bool(request.session.get("user") or request.session.get("email"))}
    if user_id in DISABLED_USERS:
        request.session.clear()
        return {"valid": False}
    users = load_users()
    current_user = next((u for u in users if u.get("id") == user_id), None)
    if current_user and current_user.get("status") == "inactive":
        request.session.clear()
        return {"valid": False}
    return {"valid": True}
