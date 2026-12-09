import re
import json
from datetime import datetime

from services.booking_service import save_booking
from services.ticket_service import create_ticket
from services.amc_service import save_amc_lead
from services.amc_management_service import load_amc_requests, save_amc_requests
from services.whatsapp_service import send_feedback_buttons

from services.whatsapp_service import (
    send_list_menu,
    send_text_message,
    send_issue_buttons,
    send_date_list,
    send_slot_list,
    send_amc_menu,
    send_membership_menu,
    send_use_whatsapp_number_button,
    send_location_request
)

from models.conversation_state import save_state, get_state


def create_amc_request(phone: str, data: dict):
    requests = load_amc_requests()
    request_id = f"INV-AMC-REQ-{len(requests)+1:04}"
    created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    request = {
        "request_id": request_id,
        "phone": phone,
        "customer_name": data.get("customer_name"),
        "email": data.get("email"),
        "plan": data.get("plan"),
        "price": data.get("price"),
        "payment_link": data.get("payment_link"),
        "status": "pending_verification",
        "created_at": created_at,
    }

    requests.append(request)
    save_amc_requests(requests)
    return request


def payment_link_with_phone(payment_link: str, phone: str):
    separator = "&" if "?" in payment_link else "?"
    return f"{payment_link}{separator}udf1={phone}"


def format_time_12h(time_str):
    try:
        return datetime.strptime(time_str, "%H:%M").strftime("%I:%M %p").lstrip("0")
    except ValueError:
        return time_str


TIME_SLOT_MAP = {
    "SLOT_9AM": "9:00 AM",
    "SLOT_10AM": "10:00 AM",
    "SLOT_11AM": "11:00 AM",
    "SLOT_12PM": "12:00 PM",
    "SLOT_1PM": "1:00 PM",
    "SLOT_2PM": "2:00 PM",
    "SLOT_3PM": "3:00 PM",
    "SLOT_4PM": "4:00 PM",
    "SLOT_5PM": "5:00 PM",
    "SLOT_6PM": "6:00 PM",
}


def format_date_display(date_str):
    try:
        return datetime.strptime(date_str, "%Y-%m-%d").strftime("%d %b %Y")
    except ValueError:
        return date_str


def save_booking_service_date(booking_id, service_date):
    with open("storage/bookings.json", "r", encoding="utf-8") as f:
        bookings = json.load(f)

    for booking in bookings:
        if booking.get("booking_id") == booking_id:
            booking["service_date"] = service_date
            break

    with open("storage/bookings.json", "w", encoding="utf-8") as f:
        json.dump(bookings, f, indent=4)


def process_user_message(phone: str, message: str, message_type: str = "text"):
    print("📌 Flow input:", phone, message)

    # =========================
    # GLOBAL HI / RESET HANDLER
    # =========================
    if message.lower() in ["hi", "hii", "hello", "start", "menu"]:
        send_list_menu(phone)
        save_state(phone, "MAIN_MENU")
        return

    current = get_state(phone)

    # =========================
    # FIRST INTERACTION
    # =========================
    if not current:
        send_list_menu(phone)
        save_state(phone, "MAIN_MENU")
        return

    state = current.get("state")
    data = current.get("data", {}) if current else {}
    print("📌 Current state:", state, "| Data:", data)

    # =========================
    # RESET AFTER COMPLETION
    # =========================
    if state in ["BOOKING_CREATED", "TICKET_CREATED", "AMC_CREATED", "MEMBERSHIP_CREATED"]:
        send_list_menu(phone)
        save_state(phone, "MAIN_MENU")
        return

    # =========================
    # MAIN MENU
    # =========================
    if state == "MAIN_MENU":

        if message == "BOOK_SERVICE":
            send_text_message(phone, "Please share your full name")
            save_state(phone, "ASK_NAME")
            return

        elif message == "AMC_PLANS":
            send_amc_menu(phone)
            save_state(phone, "AMC_SELECT")
            return

        elif message == "MEMBERSHIP_PLAN":
            send_membership_menu(phone)
            save_state(phone, "MEMBERSHIP_SELECT")
            return

        else:
            send_list_menu(phone)
            save_state(phone, "MAIN_MENU")
            return

    # =========================
    # BOOKING FLOW
    # =========================
    if state == "ASK_NAME":
        # Save customer name and move to next step
        data = current.get("data", {})
        data["customer_name"] = message
        save_state(phone, "ASK_BRAND", data)
        send_text_message(phone, "Please enter your vehicle brand")
        return

    if state == "ASK_BRAND":
        # Save vehicle brand and preserve customer data
        data = current.get("data", {})
        data["brand"] = message
        save_state(phone, "ASK_MODEL", data)
        send_text_message(phone, "Please enter your vehicle model")
        return

    if state == "ASK_MODEL":
        data = current.get("data", {})
        data["model"] = message

        send_text_message(phone, "Please enter your city")
        save_state(phone, "ASK_CITY", data)
        return

    if state == "ASK_CITY":
        data = current.get("data", {})
        data["city"] = message

        send_issue_buttons(phone)
        save_state(phone, "ASK_SERVICE_TYPE", data)
        return

    if state == "ASK_SERVICE_TYPE":
        data = current.get("data", {})

        # Map button ID to service type name
        service_map = {
            "SERVICE_GARAGE": "Service at Garage",
            "SERVICE_HOME": "Service at Home",
            "SERVICE_ROAD": "Service on Road"
        }
        data["service_type"] = service_map.get(message, message)

        # Home and Road services need location — Garage goes directly to date
        if data["service_type"] in ("Service at Home", "Service on Road"):
            save_state(phone, "ASK_LOCATION", data)
            send_location_request(phone)
            return

        # Garage: existing flow unchanged
        send_date_list(phone)
        save_state(phone, "ASK_DATE", data)
        return

    if state == "ASK_LOCATION":
        data = current.get("data", {})

        # Case 1: WhatsApp live location pin shared (comes as maps link)
        if message_type == "location":
            location_stored = message  # already formatted as Google Maps link
            send_text_message(phone, "✅ Location received! Proceeding to select date...")

        # Case 2: User tapped the button but hasn't shared pin yet — re-ask
        elif message == "SEND_LOCATION_BTN":
            send_text_message(
                phone,
                "📍 To share your live location, tap the 📎 (attachment) icon "
                "in WhatsApp → choose *Location* → send.\n\n"
                "Or simply type your full address here."
            )
            save_state(phone, "ASK_LOCATION", data)
            return

        # Case 3: User typed an address (minimum 10 characters)
        elif isinstance(message, str) and len(message.strip()) >= 10:
            location_stored = message.strip()
            send_text_message(phone, "✅ Address noted! Proceeding to select date...")

        # Case 4: Too short / invalid — re-ask
        else:
            send_text_message(
                phone,
                "Please share your location pin 📍 or type your complete address "
                "(minimum 10 characters)."
            )
            save_state(phone, "ASK_LOCATION", data)
            return

        # Store location and continue to date selection
        data["customer_location"] = location_stored
        save_state(phone, "ASK_DATE", data)
        send_date_list(phone)
        return

    if state == "ASK_DATE":
        if not message.startswith("DATE_"):
            send_date_list(phone)
            save_state(phone, "ASK_DATE", current.get("data", {}))
            return

        data = current.get("data", {})
        data["service_date"] = message.replace("DATE_", "", 1)
        data["service_date_display"] = format_date_display(data["service_date"])
        send_slot_list(phone)
        save_state(phone, "ASK_TIME_SLOT", data)
        return

    if state == "ASK_TIME_SLOT":
        selected_slot = TIME_SLOT_MAP.get(message)
        if not selected_slot:
            send_slot_list(phone)
            save_state(phone, "ASK_TIME_SLOT", current.get("data", {}))
            return

        data = current.get("data", {})
        city = data.get("city", "Unknown")
        customer_name = data.get("customer_name", "Customer")
        brand = data.get("brand", "")
        model = data.get("model", "")
        service_date = data.get("service_date", datetime.now().strftime("%Y-%m-%d"))
        service_date_display = data.get("service_date_display", format_date_display(service_date))
        
        # Build vehicle string for confirmation message
        if brand and model:
            vehicle = f"{brand} {model}"
        elif brand:
            vehicle = brand
        elif model:
            vehicle = model
        else:
            vehicle = "Unknown Vehicle"
        
        print(f"📌 Saving booking - Name: {customer_name}, City: {city}, Brand: {brand}, Model: {model}")

        service_type = data.get("service_type", "Service at Garage")
        customer_location = data.get("customer_location", "")

        booking = save_booking(
            phone=phone,
            slot=selected_slot,
            city=city,
            service_type=service_type,
            customer_name=customer_name,
            brand=brand,
            model=model,
            customer_location=customer_location
        )
        save_booking_service_date(booking["booking_id"], service_date)

        send_text_message(
            phone,
            f"✅ Your service is booked successfully.\n\n"
            f"Booking ID: {booking['booking_id']}\n"
            f"Vehicle: {vehicle}\n"
            f"Service Type: {booking['service_type']}\n"
            f"Location: {booking['city']}\n"
            f"Date: {service_date_display}\n"
            f"Time: {booking['slot']}\n\n"
            f"Our technician will contact you shortly."
        )

        print(f"📌 Booking done. Sending feedback buttons to {phone}...")
        result = send_feedback_buttons(phone)
        print(f"📌 Feedback buttons result: {result}")
        save_state(phone, "ASK_FEEDBACK")
        print(f"📌 State saved to ASK_FEEDBACK for {phone}")
        return

    # =========================
    # SUPPORT FLOW
    # =========================
    if state == "ASK_SUPPORT_ISSUE":
        ticket = create_ticket(phone, message)

        send_text_message(
            phone,
            f"🎫 Your support ticket is created.\n\n"
            f"Ticket ID: {ticket['ticket_id']}\n"
            f"Severity: {ticket['severity']}\n"
            f"Status: OPEN\n\n"
            f"Our team will contact you shortly."
        )

        send_feedback_buttons(phone)
        save_state(phone, "ASK_FEEDBACK")
        return

    # =========================
    # AMC FLOW
    # =========================
    if state == "AMC_SELECT":
        if message == "0":
            send_list_menu(phone)
            save_state(phone, "MAIN_MENU")
            return

        plan_links = {
            "1": {
                "plan": "AMC 1 Year",
                "title": "AMC 1 Year Plan",
                "price": "₹999",
                "services": "4 services",
                "payment_link": "https://u.payu.in/PAYUMN/vIznk6DxV7YD",
                "valid_till": "5 May 2027",
            },
            "2": {
                "plan": "AMC 3 Year",
                "title": "AMC 3 Year Plan",
                "price": "₹2,499",
                "services": "",
                "payment_link": "https://u.payu.in/PAYUMN/wIRbdoYGCSts",
                "valid_till": "",
            },
            "3": {
                "plan": "AMC 5 Year",
                "title": "AMC 5 Year Plan",
                "price": "₹4,499",
                "services": "",
                "payment_link": "https://u.payu.in/PAYUMN/gIln25Ve5m2P",
                "valid_till": "",
            },
        }

        plan_info = plan_links.get(message)
        if not plan_info:
            send_amc_menu(phone)
            save_state(phone, "AMC_SELECT")
            return

        send_text_message(phone, "📝 Please enter your full name:")
        save_state(phone, "AMC_COLLECT_NAME", plan_info)
        return

    if state == "AMC_COLLECT_NAME":
        if message == "0":
            send_list_menu(phone)
            save_state(phone, "MAIN_MENU")
            return

        data = current.get("data", {})
        data["customer_name"] = message.strip()
        send_text_message(phone, "📧 Please enter your email address:")
        save_state(phone, "AMC_COLLECT_EMAIL", data)
        return

    if state == "AMC_COLLECT_EMAIL":
        if message == "0":
            send_list_menu(phone)
            save_state(phone, "MAIN_MENU")
            return

        if not re.match(r"^[^@]+@[^@]+\.[^@]+$", message.strip()):
            send_text_message(phone, "❌ Invalid email. Please enter a valid email:")
            save_state(phone, "AMC_COLLECT_EMAIL", current.get("data", {}))
            return

        plan_info = current.get("data", {})
        plan_info["email"] = message.strip().lower()
        send_use_whatsapp_number_button(phone)
        save_state(phone, "AMC_CONFIRM_PHONE", plan_info)
        return

    if state == "AMC_CONFIRM_PHONE":
        if message == "0":
            send_list_menu(phone)
            save_state(phone, "MAIN_MENU")
            return

        if message != "USE_WHATSAPP_NUMBER":
            send_use_whatsapp_number_button(phone)
            save_state(phone, "AMC_CONFIRM_PHONE", current.get("data", {}))
            return

        plan_info = current.get("data", {})
        plan_info["phone"] = phone
        plan_info["payment_link"] = payment_link_with_phone(plan_info["payment_link"], phone)
        amc_request = create_amc_request(phone, plan_info)
        plan_info["request_id"] = amc_request["request_id"]

        payment_message = (
            f"✅ *{plan_info['title']} — {plan_info['price']}*\n\n"
            f"Dear {plan_info['customer_name']},\n\n"
            f"Click below to complete your payment:\n"
            f"👉 {plan_info['payment_link']}\n\n"
            f"⚡ Your plan will be activated automatically after successful payment.\n\n"
            f"0️⃣ Back to Main Menu"
        )

        send_text_message(phone, payment_message)
        save_state(phone, "MAIN_MENU")
        return

    if state == "AMC_PAYMENT_PENDING":
        if message == "0":
            send_list_menu(phone)
            save_state(phone, "MAIN_MENU")
            return

        send_text_message(
            phone,
            "Your AMC plan will be activated automatically after successful payment.\n\n"
            "0️⃣ Back to Main Menu"
        )
        return

    if state == "AMC_VEHICLE":
        data = current.get("data", {})
        data["vehicle"] = message

        send_text_message(phone, "Enter your city")
        save_state(phone, "AMC_CITY", data)
        return

    if state == "AMC_CITY":
        data = current.get("data", {})
        data["city"] = message

        send_text_message(phone, "Approx monthly usage (km)?")
        save_state(phone, "AMC_USAGE", data)
        return

    if state == "AMC_USAGE":
        data = current.get("data", {})
        data["usage"] = message

        lead = save_amc_lead(phone, data)

        send_text_message(
            phone,
            f"🚗 AMC Request Submitted\n\n"
            f"Plan: {data.get('plan')}\n"
            f"Lead ID: {lead['lead_id']}\n"
            f"Our team will contact you shortly."
        )

        send_feedback_buttons(phone)
        save_state(phone, "ASK_FEEDBACK")
        return

    # =========================
    # MEMBERSHIP FLOW - Payment Link
    # =========================
    if state == "MEMBERSHIP_SELECT":
        # Map plan IDs to website payment links
        plan_links = {
            "PLAN_LIFETIME": {
                "name": "Lifetime Plan",
                "price": "₹999",
                "link": "https://innovibemobility.com/planservice?slug=lifetime-plan"
            },
            "PLAN_1YEAR": {
                "name": "1 Year Plan",
                "price": "₹199",
                "link": "https://innovibemobility.com/planservice?slug=1-year-plan"
            },
            "PLAN_3YEARS": {
                "name": "3 Years Plan",
                "price": "₹499",
                "link": "https://innovibemobility.com/planservice?slug=3-years-plan"
            }
        }

        plan_info = plan_links.get(message, plan_links["PLAN_1YEAR"])

        # Send payment link message
        payment_message = (
            f"✅ You selected *{plan_info['name']}* ({plan_info['price']})\n\n"
            f"👉 *Click here to complete payment:*\n"
            f"{plan_info['link']}\n\n"
            f"After successful payment, your membership will be activated automatically.\n\n"
            f"For any assistance, contact our support team."
        )

        send_text_message(phone, payment_message)

        # Save lead for tracking
        from services.membership_service import save_membership_lead
        lead_data = {
            "plan": plan_info['name'],
            "price": plan_info['price'],
            "payment_link": plan_info['link'],
            "status": "PENDING_PAYMENT"
        }
        save_membership_lead(phone, lead_data)

        send_feedback_buttons(phone)
        save_state(phone, "ASK_FEEDBACK")
        return

    # =========================
    # FEEDBACK FLOW
    # =========================
    if state == "ASK_FEEDBACK":

        if message == "SATISFIED":
            send_text_message(
                phone,
                "🙏 Thank you for choosing InnoVibe Mobility!\nWe’re glad you’re satisfied 🚀"
            )
            save_state(phone, "MAIN_MENU")
            return

        elif message == "NOT_SATISFIED":
            send_text_message(
                phone,
                "We’re sorry 😔\nPlease choose another service or contact support."
            )
            send_list_menu(phone)
            save_state(phone, "MAIN_MENU")
            return

    # =========================
    # FALLBACK (ANTI-STUCK)
    # =========================
    send_list_menu(phone)
    save_state(phone, "MAIN_MENU")
    return
