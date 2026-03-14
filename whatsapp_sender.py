import os
import requests
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# ================================
# Meta WhatsApp Cloud API config
# ================================

ACCESS_TOKEN = os.getenv("WHATSAPP_ACCESS_TOKEN")
PHONE_NUMBER_ID = os.getenv("WHATSAPP_PHONE_NUMBER_ID")

GRAPH_URL = f"https://graph.facebook.com/v22.0/{PHONE_NUMBER_ID}"


# ================================
# Normalize Indian phone numbers
# ================================

def normalize_indian_number(raw_number: str):

    if not raw_number:
        return None

    digits = "".join(c for c in raw_number if c.isdigit())

    if len(digits) == 10:
        return "91" + digits

    if len(digits) == 11 and digits.startswith("0"):
        return "91" + digits[1:]

    if len(digits) == 12 and digits.startswith("91"):
        return digits

    print("❌ Invalid phone number:", raw_number)
    return None


# ================================
# Upload PDF to WhatsApp
# ================================

def upload_pdf_to_whatsapp(pdf_path: str):

    if not os.path.exists(pdf_path):
        print("❌ PDF file not found:", pdf_path)
        return None

    url = f"{GRAPH_URL}/media"

    headers = {
        "Authorization": f"Bearer {ACCESS_TOKEN}"
    }

    data = {
        "messaging_product": "whatsapp"
    }

    try:

        with open(pdf_path, "rb") as file:

            files = {
                "file": (
                    os.path.basename(pdf_path),
                    file,
                    "application/pdf"
                )
            }

            response = requests.post(url, headers=headers, files=files, data=data)

        if response.status_code in (200, 201):

            media_id = response.json().get("id")

            if media_id:
                print("📤 PDF uploaded successfully")
                print("Media ID:", media_id)
                return media_id

        print("❌ Media upload failed:", response.text)
        return None

    except Exception as e:
        print("❌ Upload error:", str(e))
        return None


# ================================
# Send WhatsApp PDF using TEMPLATE
# ================================

def send_whatsapp_pdf(to_number: str, customer_name: str, report_id: str, pdf_path: str):

    wa_number = normalize_indian_number(to_number)

    if not wa_number:
        return None

    print("📨 Sending WhatsApp to:", wa_number)
    print("📄 Local PDF:", os.path.abspath(pdf_path))

    # Upload PDF first
    media_id = upload_pdf_to_whatsapp(pdf_path)

    if not media_id:
        print("❌ Cannot send message because media upload failed")
        return None

    url = f"{GRAPH_URL}/messages"

    headers = {
        "Authorization": f"Bearer {ACCESS_TOKEN}",
        "Content-Type": "application/json"
    }

    filename = os.path.basename(pdf_path)

    payload = {
    "messaging_product": "whatsapp",
    "to": wa_number,
    "type": "template",
    "template": {
        "name": "ev_report_ready",
        "language": {
            "code": "en"
        },
        "components": [
            {
                "type": "header",
                "parameters": [
                    {
                        "type": "document",
                        "document": {
                            "id": media_id,
                            "filename": filename
                        }
                    }
                ]
            },
            {
                "type": "body",
                "parameters": [
                    {
                        "type": "text",
                        "parameter_name": "customer_name",
                        "text": customer_name
                    },
                    {
                        "type": "text",
                        "parameter_name": "report_id",
                        "text": report_id
                    }
                ]
            }
        ]
    }
}

    try:

        response = requests.post(url, headers=headers, json=payload)

        if response.status_code in (200, 201):

            msg = response.json()

            if "messages" in msg:
                msg_id = msg["messages"][0]["id"]

                print("✅ WhatsApp sent successfully")
                print("Message ID:", msg_id)

                return msg_id

        print("❌ WhatsApp send failed:", response.text)
        return None

    except Exception as e:
        print("❌ WhatsApp error:", str(e))
        return None