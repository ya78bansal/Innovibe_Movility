import json
import os
from services.booking_service import load_bookings
from services.whatsapp_service import send_technician_alert

TECH_FILE = "storage/technicians.json"
BOOKING_FILE = "storage/bookings.json"


def load_technicians():
    if not os.path.exists(TECH_FILE):
        return []

    with open(TECH_FILE, "r") as f:
        return json.load(f)


def assign_technician(booking_id):
    bookings = load_bookings()
    technicians = load_technicians()

    assigned = None

    for booking in bookings:
        if booking["booking_id"].strip() == booking_id.strip():
            city = booking["city"].strip().lower()

            for tech in technicians:
                tech_city = tech["city"].strip().lower()

                if tech_city == city:
                    booking["technician"] = tech["name"]
                    booking["technician_phone"] = tech["phone"]
                    booking["status"] = "TECH_ASSIGNED"
                    
                    send_technician_alert(tech["phone"], booking)
                    assigned = booking
                    break

    with open(BOOKING_FILE, "w") as f:
        json.dump(bookings, f, indent=4)

    return assigned