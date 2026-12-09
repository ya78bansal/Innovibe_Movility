import json
import os
import re
from datetime import date, datetime


AMC_REQUEST_FILE = "storage/amc_requests.json"
AMC_RECEIPT_DIR = "storage/amc_receipts"


PLAN_META = {
    "AMC 1 Year": {"display": "1 Year", "years": 1, "amount": "₹999"},
    "AMC 3 Year": {"display": "3 Year", "years": 3, "amount": "₹2,499"},
    "AMC 5 Year": {"display": "5 Year", "years": 5, "amount": "₹4,499"},
}


def ensure_amc_files():
    os.makedirs("storage", exist_ok=True)
    os.makedirs(AMC_RECEIPT_DIR, exist_ok=True)
    if not os.path.exists(AMC_REQUEST_FILE):
        with open(AMC_REQUEST_FILE, "w", encoding="utf-8") as f:
            json.dump([], f, indent=4)


def load_amc_requests():
    ensure_amc_files()
    try:
        with open(AMC_REQUEST_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, list) else []
    except json.JSONDecodeError:
        return []


def save_amc_requests(requests):
    ensure_amc_files()
    with open(AMC_REQUEST_FILE, "w", encoding="utf-8") as f:
        json.dump(requests, f, indent=4, ensure_ascii=False)


def get_amc_request(request_id):
    for item in load_amc_requests():
        if item.get("request_id") == request_id:
            return item
    return None


def normalize_plan(plan):
    plan = str(plan or "").strip()
    if plan in PLAN_META:
        return plan
    if "1" in plan:
        return "AMC 1 Year"
    if "3" in plan:
        return "AMC 3 Year"
    if "5" in plan:
        return "AMC 5 Year"
    return "AMC 1 Year"


def plan_display(plan):
    plan_key = normalize_plan(plan)
    return PLAN_META[plan_key]["display"]


def plan_amount(plan):
    plan_key = normalize_plan(plan)
    return PLAN_META[plan_key]["amount"]


def valid_email(email):
    return bool(re.match(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$", str(email or "").strip()))


def add_years(start_date, years):
    try:
        return start_date.replace(year=start_date.year + years)
    except ValueError:
        return start_date.replace(month=2, day=28, year=start_date.year + years)


def next_receipt_number(requests=None):
    if requests is None:
        requests = load_amc_requests()
    year = datetime.now().year
    prefix = f"AMC-{year}-"
    max_no = 0
    for item in requests:
        receipt_number = str(item.get("receipt_number", ""))
        if receipt_number.startswith(prefix):
            try:
                max_no = max(max_no, int(receipt_number.split("-")[-1]))
            except ValueError:
                pass
    return f"{prefix}{max_no + 1:03}"


def receipt_path(receipt_number):
    ensure_amc_files()
    return os.path.join(AMC_RECEIPT_DIR, f"{receipt_number}.pdf")


def process_requests_for_display():
    rows = []
    for idx, item in enumerate(load_amc_requests(), 1):
        status = str(item.get("status") or "pending_verification").lower()
        display_status = {
            "pending_verification": "Pending",
            "pending": "Pending",
            "active": "Active",
            "expired": "Expired",
        }.get(status, status.title())
        rows.append({
            **item,
            "sr_no": idx,
            "customer_name": item.get("customer_name") or "",
            "mobile": item.get("phone") or "",
            "email": item.get("email") or "",
            "plan_display": plan_display(item.get("plan")),
            "amount_display": item.get("amount_paid") or item.get("price") or plan_amount(item.get("plan")),
            "request_datetime": item.get("done_replied_at") or item.get("created_at") or "",
            "status_display": display_status,
            "status_key": display_status.lower(),
            "valid_till": item.get("valid_till") or "",
            "receipt_number": item.get("receipt_number") or "",
        })
    return rows


def build_activation_update(request_id, customer_name, mobile, email):
    if not customer_name or not str(customer_name).strip():
        return None, "Customer name is required"
    if not mobile or not str(mobile).strip():
        return None, "Mobile number is required"
    if not valid_email(email):
        return None, "Enter a valid email address"

    requests = load_amc_requests()
    for item in requests:
        if item.get("request_id") != request_id:
            continue

        plan_key = normalize_plan(item.get("plan"))
        activation_date = date.today()
        valid_till = add_years(activation_date, PLAN_META[plan_key]["years"])
        receipt_number = item.get("receipt_number") or next_receipt_number(requests)

        item["customer_name"] = customer_name.strip()
        item["phone"] = str(mobile).strip()
        item["email"] = email.strip().lower()
        item["plan"] = plan_key
        item["amount_paid"] = item.get("amount_paid") or item.get("price") or PLAN_META[plan_key]["amount"]
        item["activation_date"] = activation_date.strftime("%Y-%m-%d")
        item["valid_till"] = valid_till.strftime("%Y-%m-%d")
        item["status"] = "active"
        item["receipt_number"] = receipt_number
        item["receipt_path"] = receipt_path(receipt_number)
        item["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        save_amc_requests(requests)
        return item, None

    return None, "AMC request not found"
