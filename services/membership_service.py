import json
import os
from datetime import datetime

MEMBERSHIP_FILE = "storage/membership_leads.json"


def load_membership():
    if not os.path.exists(MEMBERSHIP_FILE):
        return []

    with open(MEMBERSHIP_FILE, "r") as f:
        return json.load(f)


def save_membership_lead(phone, data):
    leads = load_membership()

    lead_id = f"INV-MEM-{len(leads)+1:04}"

    lead = {
        "lead_id": lead_id,
        "phone": data.get("phone", phone),
        "customer_name": data.get("customer_name", "Guest"),
        "plan": data.get("plan"),
        "price": data.get("price", ""),
        "payment_link": data.get("payment_link", ""),
        "vehicle": data.get("vehicle", ""),
        "city": data.get("city", ""),
        "status": data.get("status", "NEW"),
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }

    leads.append(lead)

    with open(MEMBERSHIP_FILE, "w") as f:
        json.dump(leads, f, indent=4)

    return lead
