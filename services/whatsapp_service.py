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
                            {"id": "BATTERY_CHECK", "title": "Battery Health Check"},
                            {"id": "ROADSIDE", "title": "Roadside Assistance"},
                            {"id": "AMC_PLANS", "title": "AMC Plans"},
                            {"id": "SUPPORT", "title": "Talk to Support"}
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
                "text": "🔧 Please select your service issue"
            },
            "action": {
                "buttons": [
                    {
                        "type": "reply",
                        "reply": {
                            "id": "BATTERY_DIAGNOSTICS",
                            "title": "Battery"
                        }
                    },
                    {
                        "type": "reply",
                        "reply": {
                            "id": "CHARGING_ISSUE",
                            "title": "Charging"
                        }
                    },
                    {
                        "type": "reply",
                        "reply": {
                            "id": "MOTOR_CHECK",
                            "title": "Motor"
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
                            "title": "Satisfied ✅"
                        }
                    },
                    {
                        "type": "reply",
                        "reply": {
                            "id": "NOT_SATISFIED",
                            "title": "Not Satisfied ❌"
                        }
                    }
                ]
            }
        }
    }

    requests.post(url, headers=headers, json=payload)
