from services.booking_service import save_booking
from services.ticket_service import create_ticket
from services.amc_service import save_amc_lead
from services.whatsapp_service import send_feedback_buttons

from services.whatsapp_service import (
    send_list_menu,
    send_text_message,
    send_issue_buttons,
    send_slot_list,
    send_amc_menu,
    send_membership_menu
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
        
        booking = save_booking(
            phone=phone,
            slot=selected_slot,
            city=city,
            service_type=service_type,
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
