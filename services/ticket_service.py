import json
import os
from datetime import datetime

TICKET_FILE = "storage/tickets.json"


def load_tickets():
    if not os.path.exists(TICKET_FILE):
        return []

    with open(TICKET_FILE, "r") as f:
        return json.load(f)


def create_ticket(phone, issue):
    tickets = load_tickets()

    ticket_id = f"INV-TK-{len(tickets)+1:04}"

    severity = "LOW"
    if "battery" in issue.lower():
        severity = "HIGH"
    elif "delay" in issue.lower():
        severity = "MEDIUM"

    ticket = {
        "ticket_id": ticket_id,
        "phone": phone,
        "issue": issue,
        "severity": severity,
        "status": "OPEN",
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }

    tickets.append(ticket)

    with open(TICKET_FILE, "w") as f:
        json.dump(tickets, f, indent=4)

    return ticket