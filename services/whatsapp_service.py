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
            "body": {
                "text": "📅 Available Service Slots"
            },
            "action": {
                "button": "Select Slot",
                "sections": [
                    {
                        "title": "Available Slots",
                        "rows": [
                            {
                                "id": "TODAY_4PM",
                                "title": "Today - 4:00 PM"
                            },
                            {
                                "id": "TOMORROW_10AM",
                                "title": "Tomorrow - 10:00 AM"
                            },
                            {
                                "id": "TOMORROW_3PM",
                                "title": "Tomorrow - 3:00 PM"
                            }
                        ]
                    }
                ]
            }
        }
    }

    response = requests.post(GRAPH_URL, headers=headers, json=payload)
    print("Slot List Response:", response.text)
    _save_outgoing(to_number, "[Slot List] 📅 Available Service Slots: Today 4PM / Tomorrow 10AM / Tomorrow 3PM", "interactive")
    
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
    import requests
    import os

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
            "type": "list",
            "body": {
                "text": "Choose your AMC plan"
            },
            "action": {
                "button": "Select Plan",
                "sections": [
                    {
                        "title": "AMC Plans",
                        "rows": [
                            {
                                "id": "AMC_BASIC",
                                "title": "Basic Plan"
                            },
                            {
                                "id": "AMC_PREMIUM",
                                "title": "Premium Plan"
                            },
                            {
                                "id": "AMC_FLEET",
                                "title": "Fleet Plan"
                            }
                        ]
                    }
                ]
            }
        }
    }

    response = requests.post(url, headers=headers, json=payload)
    print("📤 AMC MENU RESPONSE:", response.text)
    _save_outgoing(phone, "[AMC Menu] Choose your AMC plan: Basic Plan / Premium Plan / Fleet Plan", "interactive")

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
