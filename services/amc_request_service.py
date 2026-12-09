
import json
import os
from datetime import datetime


AMC_REQUEST_FILE = "storage/amc_requests.json"


def load_amc_requests():
    try:
        with open(AMC_REQUEST_FILE, "r", encoding="utf-8") as f:
            content = f.read().strip()
            return json.loads(content) if content else []
    except (json.JSONDecodeError, FileNotFoundError):
        return []


def save_amc_request(phone, data):
    requests = load_amc_requests()

    request_id = f"INV-AMC-REQ-{len(requests)+1:04}"
    replied_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    request = {
        "request_id": request_id,
        "phone": phone,
        "plan": data.get("plan"),
        "price": data.get("price"),
        "payment_link": data.get("payment_link"),
        "done_replied_at": replied_at,
        "status": "pending_verification",
        "created_at": replied_at,
    }

    os.makedirs(os.path.dirname(AMC_REQUEST_FILE), exist_ok=True)
    requests.append(request)

    with open(AMC_REQUEST_FILE, "w", encoding="utf-8") as f:
        json.dump(requests, f, indent=4, ensure_ascii=False)

    return request
