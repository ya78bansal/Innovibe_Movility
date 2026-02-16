import json
import os
from datetime import datetime

STATUS_FILE = "storage/status.json"
os.makedirs("storage", exist_ok=True)

def load_status():
    if not os.path.exists(STATUS_FILE):
        return {}
    try:
        with open(STATUS_FILE, "r") as f:
            return json.load(f)
    except:
        return {}

def save_status(data):
    with open(STATUS_FILE, "w") as f:
        json.dump(data, f, indent=2)

def mark_sent(service_id, sent_customer, sent_technician):
    data = load_status()
    data[service_id] = {
        "sent_customer": sent_customer,
        "sent_technician": sent_technician,
        "last_sent": datetime.now().strftime("%Y-%m-%d %H:%M")
    }
    save_status(data)

def get_status(service_id):
    data = load_status()
    return data.get(service_id)

def get_stats():
    data = load_status()
    total = len(data)
    sent = 0
    pending = 0

    for _, v in data.items():
        if v.get("sent_customer") and v.get("sent_technician"):
            sent += 1
        else:
            pending += 1

    return {
        "total": total,
        "sent": sent,
        "pending": pending
    }
