import os
import requests
from dotenv import load_dotenv

load_dotenv()

ACCESS_TOKEN = os.getenv("WHATSAPP_ACCESS_TOKEN")
PHONE_NUMBER_ID = os.getenv("WHATSAPP_PHONE_NUMBER_ID")

GRAPH_URL = f"https://graph.facebook.com/v22.0/{PHONE_NUMBER_ID}/messages"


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
    return response.status_code == 200
