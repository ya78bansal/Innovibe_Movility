# whatsapp_sender.py

from twilio.rest import Client
import os

# You can use env variables OR directly paste values here for testing
TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID", "AC1db862aeb7a2ba02cee37115f5f9c2fc")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN", "e34b32b33df5f98ac5715fdf8941eba9")

# Twilio Sandbox WhatsApp number
TWILIO_WHATSAPP_FROM = "whatsapp:+14155238886"

client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)


def normalize_indian_number(raw_number: str) -> str:
    """
    Converts:
    9876543210 -> +919876543210
    09876543210 -> +919876543210
    +919876543210 -> +919876543210
    """
    if not raw_number:
        return ""

    digits = "".join(c for c in raw_number if c.isdigit())

    if len(digits) == 10:
        return "+91" + digits
    elif len(digits) == 11 and digits.startswith("0"):
        return "+91" + digits[1:]
    elif len(digits) == 12 and digits.startswith("91"):
        return "+" + digits
    elif raw_number.startswith("+"):
        return raw_number

    return ""


def send_whatsapp_pdf(to_number: str, message: str, pdf_url: str):
    wa_number = normalize_indian_number(to_number)

    if not wa_number:
        print("❌ Invalid WhatsApp number:", to_number)
        return None

    msg = client.messages.create(
        from_=TWILIO_WHATSAPP_FROM,
        to=f"whatsapp:{wa_number}",
        body=message,
        media_url=[pdf_url]
    )

    print("✅ WhatsApp sent to", wa_number, "SID:", msg.sid)
    return msg.sid
