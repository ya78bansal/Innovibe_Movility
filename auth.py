import json
import os
import hashlib

USERS_FILE = "data/users.json"


def hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def verify_password(password: str, hashed: str) -> bool:
    return hash_password(password) == hashed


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


def authenticate(username: str, password: str) -> bool:
    users = load_users()
    if username not in users:
        return False
    return verify_password(password, users[username]["password"])


def change_password(username: str, new_password: str):
    users = load_users()
    if username not in users:
        raise ValueError("User not found")

    users[username]["password"] = hash_password(new_password)
    save_users(users)


def create_user(username: str, password: str):
    users = load_users()
    users[username] = {
        "password": hash_password(password)
    }
    save_users(users)
