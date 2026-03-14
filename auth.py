import json
import os
import hashlib

USERS_FILE = "data/users.json"


# ---------------- PASSWORD UTILS ----------------

def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def verify_password(password: str, hashed: str) -> bool:
    return hash_password(password) == hashed


# ---------------- FILE HANDLING ----------------

def load_users():
    if not os.path.exists(USERS_FILE):
        return {}

    with open(USERS_FILE, "r", encoding="utf-8") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return {}


def save_users(users: dict):
    os.makedirs(os.path.dirname(USERS_FILE), exist_ok=True)
    with open(USERS_FILE, "w", encoding="utf-8") as f:
        json.dump(users, f, indent=2)


# ---------------- AUTH FUNCTIONS ----------------

def authenticate(username: str, password: str) -> bool:
    users = load_users()
    if username not in users:
        return False
    return verify_password(password, users[username]["password"])


# ✅ FIXED FUNCTION (matches app.py)
def change_password(username: str, old_password: str, new_password: str) -> bool:
    users = load_users()

    if username not in users:
        return False

    # Verify old password first
    if not verify_password(old_password, users[username]["password"]):
        return False

    # Save new password
    users[username]["password"] = hash_password(new_password)
    save_users(users)

    return True


def create_user(username: str, password: str):
    users = load_users()

    users[username] = {
        "password": hash_password(password)
    }

    save_users(users)
