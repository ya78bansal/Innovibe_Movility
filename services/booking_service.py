import json
import os
from datetime import datetime

BOOKING_FILE = "storage/bookings.json"


def load_bookings():
    if not os.path.exists(BOOKING_FILE):
        return []

    with open(BOOKING_FILE, "r") as f:
        return json.load(f)


def save_booking(phone, slot, city, service_type="Battery Diagnostics", customer_name="", brand="", model="", customer_location=""):
    bookings = load_bookings()

    booking_id = f"INV-BK-{len(bookings)+1:04}"
    
    # Build vehicle string from brand and model, fallback to "Unknown Vehicle"
    if brand and model:
        vehicle = f"{brand} {model}"
    elif brand:
        vehicle = brand
    elif model:
        vehicle = model
    else:
        vehicle = "Unknown Vehicle"

    booking = {
        "booking_id": booking_id,
        "phone": phone,
        "vehicle": vehicle,
        "brand": brand,
        "model": model,
        "service_type": service_type,
        "city": city,
        "slot": slot,
        "timeslot": slot,
        "status": "PENDING",
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "customer_name": customer_name,
        "customer_location": customer_location
    }

    bookings.append(booking)

    with open(BOOKING_FILE, "w") as f:
        json.dump(bookings, f, indent=4)

    return booking

def update_booking_status(booking_id, new_status):
    bookings = load_bookings()

    for booking in bookings:
        if booking["booking_id"] == booking_id:
            booking["status"] = new_status
            break

    with open(BOOKING_FILE, "w") as f:
        json.dump(bookings, f, indent=4)

    return {"success": True}
