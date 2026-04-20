import json
import os
from datetime import datetime

AMC_FILE = "storage/amc_leads.json"


def load_amc():
    if not os.path.exists(AMC_FILE):
        return []

    with open(AMC_FILE, "r") as f:
        return json.load(f)


def save_amc_lead(phone, data):
    leads = load_amc()

    lead_id = f"INV-AMC-{len(leads)+1:04}"

    lead = {
        "lead_id": lead_id,
        "phone": phone,
        "vehicle": data.get("vehicle"),
        "city": data.get("city"),
        "usage": data.get("usage"),
        "status": "NEW",
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }

    leads.append(lead)

    with open(AMC_FILE, "w") as f:
        json.dump(leads, f, indent=4)

    return lead