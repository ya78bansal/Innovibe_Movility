from services.booking_service import save_booking
from services.ticket_service import create_ticket
from services.amc_service import save_amc_lead
from services.whatsapp_service import send_feedback_buttons

from services.whatsapp_service import (
    send_list_menu,
    send_text_message,
    send_issue_buttons,
    send_slot_list,
    send_amc_menu
)

from models.conversation_state import save_state, get_state


def process_user_message(phone: str, message: str):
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
    if state in ["BOOKING_CREATED", "TICKET_CREATED", "AMC_CREATED"]:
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

        elif message == "BATTERY_CHECK":
            send_text_message(phone, "Please share your vehicle details")
            save_state(phone, "BATTERY_FLOW")
            return

        elif message == "ROADSIDE":
            send_text_message(phone, "Please share your city or live location")
            save_state(phone, "ROADSIDE_FLOW")
            return

        elif message == "AMC_PLANS":
            send_amc_menu(phone)
            save_state(phone, "AMC_SELECT")
            return

        elif message == "SUPPORT":
            send_text_message(phone, "Please describe your issue")
            save_state(phone, "ASK_SUPPORT_ISSUE")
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
        save_state(phone, "ASK_ISSUE", data)
        return

    if state == "ASK_ISSUE":
        data = current.get("data", {})
        data["issue"] = message

        send_slot_list(phone)
        save_state(phone, "ASK_SLOT", data)
        return

    if state == "ASK_SLOT":
        slot_map = {
            "TODAY_4PM": "Today - 4:00 PM",
            "TOMORROW_10AM": "Tomorrow - 10:00 AM",
            "TOMORROW_3PM": "Tomorrow - 3:00 PM"
        }

        selected_slot = slot_map.get(message, "Tomorrow - 10:00 AM")

        data = current.get("data", {})
        city = data.get("city", "Unknown")
        customer_name = data.get("customer_name", "Customer")
        brand = data.get("brand", "")
        model = data.get("model", "")
        
        print(f"📌 Saving booking - Name: {customer_name}, City: {city}, Brand: {brand}, Model: {model}")

        booking = save_booking(
            phone=phone,
            slot=selected_slot,
            city=city,
            customer_name=customer_name,
            brand=brand,
            model=model
        )

        send_text_message(
            phone,
            f"✅ Your service is booked successfully.\n\n"
            f"Booking ID: {booking['booking_id']}\n"
            f"Vehicle: {vehicle}\n"
            f"Service Type: {booking['service_type']}\n"
            f"Location: {booking['city']}\n"
            f"Time: {booking['slot']}\n\n"
            f"Our technician will contact you shortly."
        )

        send_feedback_buttons(phone)
        save_state(phone, "ASK_FEEDBACK")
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
        plan_map = {
            "AMC_BASIC": "Basic",
            "AMC_PREMIUM": "Premium",
            "AMC_FLEET": "Fleet"
        }

        selected_plan = plan_map.get(message, "Basic")

        send_text_message(
            phone,
            f"✅ You selected {selected_plan} AMC Plan.\n\n"
            f"Please enter your vehicle (e.g., Ola S1)"
        )

        save_state(phone, "AMC_VEHICLE", {"plan": selected_plan})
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
