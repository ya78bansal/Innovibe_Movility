import json
import os
from datetime import datetime

STATUS_FILE = "data/status.json"

# Ensure file exists
os.makedirs("data", exist_ok=True)
if not os.path.exists(STATUS_FILE):
    with open(STATUS_FILE, "w") as f:
        json.dump({}, f)

def load_status():
    with open(STATUS_FILE, "r") as f:
        return json.load(f)

def save_status(data):
    with open(STATUS_FILE, "w") as f:
        json.dump(data, f, indent=2)

def mark_sent(service_id: str, sent_customer: bool, sent_technician: bool):
    data = load_status()

    if service_id not in data:
        data[service_id] = {
            "sent_customer": False,
            "sent_technician": False,
            "last_sent": None
        }

    if sent_customer:
        data[service_id]["sent_customer"] = True

    if sent_technician:
        data[service_id]["sent_technician"] = True

    data[service_id]["last_sent"] = datetime.now().strftime("%Y-%m-%d %H:%M")

    save_status(data)

def get_status(service_id: str):
    data = load_status()
    return data.get(service_id, {
        "sent_customer": False,
        "sent_technician": False,
        "last_sent": None
    })

def is_fully_sent(service_id: str):
    s = get_status(service_id)
    return s["sent_customer"] and s["sent_technician"]

def get_stats(total_records: int):
    data = load_status()
    sent = 0

    for _, v in data.items():
        if v.get("sent_customer") and v.get("sent_technician"):
            sent += 1

    pending = max(total_records - sent, 0)

    return {
        "total": total_records,
        "sent": sent,
        "pending": pending
    }
