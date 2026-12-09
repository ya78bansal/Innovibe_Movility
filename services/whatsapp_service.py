import os
import requests
from dotenv import load_dotenv

load_dotenv()

ACCESS_TOKEN = os.getenv("WHATSAPP_ACCESS_TOKEN")
PHONE_NUMBER_ID = os.getenv("WHATSAPP_PHONE_NUMBER_ID")

GRAPH_URL = f"https://graph.facebook.com/v22.0/{PHONE_NUMBER_ID}/messages"


def _save_outgoing(phone: str, content: str, message_type: str = "text"):
    """Helper: save outgoing bot message to chat database"""
    try:
        from services.chat_service import save_message
        save_message(
            phone=phone,
            content=content,
            direction="outgoing",
            message_type=message_type,
            status="sent"
        )
    except Exception as e:
        print(f"⚠️ Could not save outgoing message: {e}")


def send_list_menu(to_number: str):
    headers = {
        "Authorization": f"Bearer {ACCESS_TOKEN}",
        "Content-Type": "application/json"
    }

    payload = {
        "messaging_product": "whatsapp",
        "to": to_number,
        "type": "interactive",
        "interactive": {
            "type": "list",
            "body": {
                "text": "Welcome to InnoVibe Mobility 🚀\nHow can we help you today?"
            },
            "action": {
                "button": "Select Service",
                "sections": [
                    {
                        "title": "Available Services",
                        "rows": [
                            {"id": "BOOK_SERVICE", "title": "Book EV Service"},
                            {"id": "AMC_PLANS", "title": "AMC Plans"},
                            {"id": "MEMBERSHIP_PLAN", "title": "Membership Plan"}
                        ]
                    }
                ]
            }
        }
    }

    response = requests.post(GRAPH_URL, headers=headers, json=payload)
    print("WhatsApp Menu Response:", response.text)
    _save_outgoing(to_number, "[Menu] Welcome to InnoVibe Mobility 🚀 - How can we help you today?", "interactive")


def send_text_message(to_number: str, text: str):
    headers = {
        "Authorization": f"Bearer {ACCESS_TOKEN}",
        "Content-Type": "application/json"
    }

    payload = {
        "messaging_product": "whatsapp",
        "to": to_number,
        "type": "text",
        "text": {
            "body": text
        }
    }

    response = requests.post(GRAPH_URL, headers=headers, json=payload)
    print("Text Message Response:", response.text)
    _save_outgoing(to_number, text, "text")


def send_issue_buttons(to_number: str):
    headers = {
        "Authorization": f"Bearer {ACCESS_TOKEN}",
        "Content-Type": "application/json"
    }

    payload = {
        "messaging_product": "whatsapp",
        "to": to_number,
        "type": "interactive",
        "interactive": {
            "type": "button",
            "body": {
                "text": "🔧 Please select your service type"
            },
            "action": {
                "buttons": [
                    {
                        "type": "reply",
                        "reply": {
                            "id": "SERVICE_GARAGE",
                            "title": "Service at Garage"
                        }
                    },
                    {
                        "type": "reply",
                        "reply": {
                            "id": "SERVICE_HOME",
                            "title": "Service at Home"
                        }
                    },
                    {
                        "type": "reply",
                        "reply": {
                            "id": "SERVICE_ROAD",
                            "title": "Service on Road"
                        }
                    }
                ]
            }
        }
    }

    response = requests.post(GRAPH_URL, headers=headers, json=payload)
    print("Issue Button Response:", response.text)
    _save_outgoing(to_number, "[Buttons] 🔧 Please select your service type: Service at Garage / Service at Home / Service on Road", "interactive")


def send_date_list(to_number: str):
    from datetime import date, timedelta

    headers = {
        "Authorization": f"Bearer {ACCESS_TOKEN}",
        "Content-Type": "application/json"
    }

    rows = []
    today = date.today()
    for i in range(5):
        service_date = today + timedelta(days=i)
        if i == 0:
            label = f"Today - {service_date.strftime('%d %b')}"
        elif i == 1:
            label = f"Tomorrow - {service_date.strftime('%d %b')}"
        else:
            label = service_date.strftime("%A - %d %b")
        rows.append({
            "id": f"DATE_{service_date.strftime('%Y-%m-%d')}",
            "title": label
        })

    payload = {
        "messaging_product": "whatsapp",
        "to": to_number,
        "type": "interactive",
        "interactive": {
            "type": "list",
            "header": {
                "type": "text",
                "text": "📅 Select Service Date"
            },
            "body": {
                "text": "Choose your preferred date for service"
            },
            "action": {
                "button": "View Dates",
                "sections": [
                    {
                        "title": "Available Dates",
                        "rows": rows
                    }
                ]
            }
        }
    }

    response = requests.post(GRAPH_URL, headers=headers, json=payload)
    print("Date List Response:", response.text)
    _save_outgoing(to_number, "[Date List] Select service date: today plus next 4 days", "interactive")


def send_slot_list(to_number: str):
    headers = {
        "Authorization": f"Bearer {ACCESS_TOKEN}",
        "Content-Type": "application/json"
    }

    payload = {
        "messaging_product": "whatsapp",
        "to": to_number,
        "type": "interactive",
        "interactive": {
            "type": "list",
            "header": {
                "type": "text",
                "text": "🕐 Select Service Time"
            },
            "body": {
                "text": "Choose your preferred time slot\n⏰ Available: 9 AM – 6 PM"
            },
            "action": {
                "button": "View Time Slots",
                "sections": [
                    {
                        "title": "Available Time Slots",
                        "rows": [
                            {"id": "SLOT_9AM", "title": "9:00 AM"},
                            {"id": "SLOT_10AM", "title": "10:00 AM"},
                            {"id": "SLOT_11AM", "title": "11:00 AM"},
                            {"id": "SLOT_12PM", "title": "12:00 PM"},
                            {"id": "SLOT_1PM", "title": "1:00 PM"},
                            {"id": "SLOT_2PM", "title": "2:00 PM"},
                            {"id": "SLOT_3PM", "title": "3:00 PM"},
                            {"id": "SLOT_4PM", "title": "4:00 PM"},
                            {"id": "SLOT_5PM", "title": "5:00 PM"},
                            {"id": "SLOT_6PM", "title": "6:00 PM"}
                        ]
                    }
                ]
            }
        }
    }

    response = requests.post(GRAPH_URL, headers=headers, json=payload)
    print("Slot List Response:", response.text)
    _save_outgoing(to_number, "[Time Slots] 9:00 AM / 10:00 AM / 11:00 AM / 12:00 PM / 1:00 PM / 2:00 PM / 3:00 PM / 4:00 PM / 5:00 PM / 6:00 PM", "interactive")


def send_use_whatsapp_number_button(to_number: str):
    headers = {
        "Authorization": f"Bearer {ACCESS_TOKEN}",
        "Content-Type": "application/json"
    }

    payload = {
        "messaging_product": "whatsapp",
        "to": to_number,
        "type": "interactive",
        "interactive": {
            "type": "button",
            "body": {
                "text": "Use your WhatsApp number for this AMC booking?"
            },
            "action": {
                "buttons": [
                    {
                        "type": "reply",
                        "reply": {
                            "id": "USE_WHATSAPP_NUMBER",
                            "title": "📱 Use My WhatsApp Number"
                        }
                    }
                ]
            }
        }
    }

    response = requests.post(GRAPH_URL, headers=headers, json=payload)
    print("Use WhatsApp Number Button Response:", response.text)
    _save_outgoing(to_number, "[Button] 📱 Use My WhatsApp Number", "interactive")

def send_location_request(to_number: str):
    headers = {
        "Authorization": f"Bearer {ACCESS_TOKEN}",
        "Content-Type": "application/json"
    }

    payload = {
        "messaging_product": "whatsapp",
        "to": to_number,
        "type": "interactive",
        "interactive": {
            "type": "button",
            "body": {
                "text": (
                    "📍 *Share Your Location*\n\n"
                    "So our technician can reach you, please share your location.\n\n"
                    "Tap the button below, or type your full address manually."
                )
            },
            "action": {
                "buttons": [
                    {
                        "type": "reply",
                        "reply": {
                            "id": "SEND_LOCATION_BTN",
                            "title": "📍 Share My Location"
                        }
                    }
                ]
            }
        }
    }

    response = requests.post(GRAPH_URL, headers=headers, json=payload)
    print("Location Request Response:", response.text)
    _save_outgoing(to_number, "[Location Request] 📍 Share Your Location", "interactive")


def send_technician_alert(to_number: str, booking: dict):
    text = (
        f"🚨 New EV Service Request\n\n"
        f"Booking ID: {booking['booking_id']}\n"
        f"City: {booking['city']}\n"
        f"Slot: {booking['slot']}\n"
        f"Vehicle: {booking['vehicle']}\n"
    )

    send_text_message(to_number, text)

def send_amc_menu(phone):
    message = (
        "🔧 *AMC Plans — InnoVibe Care.EV*\n\n"
        "Choose your AMC plan:\n\n"
        "1️⃣ 1 Year Plan — ₹999\n"
        "2️⃣ 3 Year Plan — ₹2,499\n"
        "3️⃣ 5 Year Plan — ₹4,499\n\n"
        "Reply with 1, 2, or 3 to proceed\n"
        "0️⃣ Back to Main Menu"
    )

    send_text_message(phone, message)

def send_membership_menu(phone):
    import requests
    import os

    ACCESS_TOKEN = os.getenv("WHATSAPP_ACCESS_TOKEN")
    PHONE_NUMBER_ID = os.getenv("WHATSAPP_PHONE_NUMBER_ID")

    url = f"https://graph.facebook.com/v22.0/{PHONE_NUMBER_ID}/messages"

    headers = {
        "Authorization": f"Bearer {ACCESS_TOKEN}",
        "Content-Type": "application/json"
    }

    # First send plan details with pricing
    plan_details_text = """⭐ *InnoVibe Mobility Membership Plans*

*1️⃣ Lifetime Plan* - ₹999
✓ 10% Discount on Labour & Spare Parts
✓ 1 Free EV Service at Home
✓ 1 Free On-Road Assistance
✓ 1 Free Battery Diagnostic

*2️⃣ 1 Year Plan* - ₹199
✓ 10% Discount on Labour & Spare Parts
✓ 1 Free EV Service at Home
✓ 1 Free On-Road Assistance
✓ 1 Free Battery Diagnostic

*3️⃣ 3 Years Plan* - ₹499
✓ 10% Discount on Labour & Spare Parts
✓ 1 Free EV Service at Home
✓ 1 Free On-Road Assistance
✓ 1 Free Battery Diagnostic

Select a plan to get payment link 👇"""

    # Send text first with details
    text_payload = {
        "messaging_product": "whatsapp",
        "to": phone,
        "type": "text",
        "text": {
            "body": plan_details_text
        }
    }

    response = requests.post(url, headers=headers, json=text_payload)
    print("📤 PLAN DETAILS TEXT RESPONSE:", response.text)
    _save_outgoing(phone, plan_details_text, "text")

    # Then send list menu
    payload = {
        "messaging_product": "whatsapp",
        "to": phone,
        "type": "interactive",
        "interactive": {
            "type": "list",
            "body": {
                "text": "Choose your plan to complete payment:"
            },
            "action": {
                "button": "Select Plan",
                "sections": [
                    {
                        "title": "Membership Plans",
                        "rows": [
                            {
                                "id": "PLAN_LIFETIME",
                                "title": "Lifetime Plan",
                                "description": "₹999 - 120 months validity"
                            },
                            {
                                "id": "PLAN_1YEAR",
                                "title": "1 Year Plan",
                                "description": "₹199 - 12 months validity"
                            },
                            {
                                "id": "PLAN_3YEARS",
                                "title": "3 Years Plan",
                                "description": "₹499 - 36 months validity"
                            }
                        ]
                    }
                ]
            }
        }
    }

    response = requests.post(url, headers=headers, json=payload)
    print("📤 MEMBERSHIP MENU RESPONSE:", response.text)
    _save_outgoing(phone, "[Membership Plans] Lifetime ₹999 / 1 Year ₹199 / 3 Years ₹499 - Choose your plan to complete payment", "interactive")

def send_feedback_buttons(phone):
    import requests, os

    ACCESS_TOKEN = os.getenv("WHATSAPP_ACCESS_TOKEN")
    PHONE_NUMBER_ID = os.getenv("WHATSAPP_PHONE_NUMBER_ID")

    url = f"https://graph.facebook.com/v22.0/{PHONE_NUMBER_ID}/messages"

    headers = {
        "Authorization": f"Bearer {ACCESS_TOKEN}",
        "Content-Type": "application/json"
    }

    payload = {
        "messaging_product": "whatsapp",
        "to": phone,
        "type": "interactive",
        "interactive": {
            "type": "button",
            "body": {
                "text": "Are you satisfied with the service?"
            },
            "action": {
                "buttons": [
                    {
                        "type": "reply",
                        "reply": {
                            "id": "SATISFIED",
                            "title": "Satisfied"
                        }
                    },
                    {
                        "type": "reply",
                        "reply": {
                            "id": "NOT_SATISFIED",
                            "title": "Not Satisfied"
                        }
                    }
                ]
            }
        }
    }

    response = requests.post(url, headers=headers, json=payload)
    print(f"📤 Feedback buttons sent to {phone}: {response.status_code}")
    print(f"📤 Feedback response: {response.text}")
    _save_outgoing(phone, "[Feedback] Are you satisfied with the service? Satisfied / Not Satisfied", "interactive")
    return response.status_code == 200
