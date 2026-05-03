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


# ================================
# Register Phone Number with Meta
# ================================

def register_phone_number(otp_code: str, verification_method: str = "SMS"):
    """
    Register phone number with Meta WhatsApp Business API.
    Call this after OTP verification is done in Meta Dashboard.

    Args:
        otp_code: 6-digit OTP received via SMS/Voice
        verification_method: "SMS" or "VOICE"

    Returns:
        dict: API response with success status
    """
    # Registration endpoint (different from messaging endpoint)
    # Use Phone Number ID in the URL
    url = f"https://graph.facebook.com/v22.0/{PHONE_NUMBER_ID}/register"

    headers = {
        "Authorization": f"Bearer {ACCESS_TOKEN}",
        "Content-Type": "application/x-www-form-urlencoded"
    }

    payload = {
        "messaging_product": "whatsapp",
        "pin": otp_code,
        "verification_method": verification_method
    }

    try:
        print("📞 Registering phone number...")
        print(f"URL: {url}")
        print(f"Phone Number ID: {PHONE_NUMBER_ID}")
        print(f"Verification Method: {verification_method}")

        response = requests.post(url, data=payload, headers=headers)

        print(f"\n📤 Response Status: {response.status_code}")
        print(f"📤 Response: {response.text}")

        if response.status_code in (200, 201):
            result = response.json()
            print("\n✅ Phone number registered successfully!")
            print(f"✅ Status: {result.get('status', 'Unknown')}")
            return {
                "success": True,
                "status_code": response.status_code,
                "response": result
            }
        else:
            print(f"\n❌ Registration failed: {response.text}")
            return {
                "success": False,
                "status_code": response.status_code,
                "error": response.text
            }

    except Exception as e:
        print(f"\n❌ Registration error: {str(e)}")
        return {
            "success": False,
            "error": str(e)
        }


# ================================
# Meta Templates
# ================================

def get_approved_templates():
    import os, requests, logging
    
    ACCESS_TOKEN = os.getenv("WHATSAPP_ACCESS_TOKEN")
    WABA_ID = os.getenv("WHATSAPP_WABA_ID", "1304342794870218")
    
    url = f"https://graph.facebook.com/v20.0/{WABA_ID}/message_templates"
    headers = {"Authorization": f"Bearer {ACCESS_TOKEN}"}
    params = {"limit": 100}
    
    response = requests.get(url, headers=headers, params=params)
    data = response.json()
    
    logging.info(f"Meta API response: {data}")
    
    templates = data.get("data", [])
    
    approved = [t for t in templates if t.get("status") in 
                ["APPROVED", "ACTIVE", "Active - Quality pen",
                 "Active - Quality pending", "active", "approved",
                 "ACTIVE_QUALITY_PENDING", "ACTIVE_HIGH_QUALITY",
                 "ACTIVE_LOW_QUALITY"]]
    
    result = []
    for t in approved:
        result.append({
            "name": t.get("name"),
            "category": t.get("category"),
            "language": t.get("language"),
            "status": t.get("status"),
            "components": t.get("components", [])
        })
    
    return result

def send_template_message(phone, template_name, language_code, parameters):
    PHONE_NUMBER_ID = os.getenv("WHATSAPP_PHONE_NUMBER_ID")
    ACCESS_TOKEN = os.getenv("WHATSAPP_ACCESS_TOKEN")
    url = f"https://graph.facebook.com/v20.0/{PHONE_NUMBER_ID}/messages"
    headers = {
        "Authorization": f"Bearer {ACCESS_TOKEN}",
        "Content-Type": "application/json"
    }
    # Build components - only add body component if parameters exist
    components = []
    if parameters:
        components.append({
            "type": "body",
            "parameters": [{"type": "text", "text": str(p)} for p in parameters]
        })
    payload = {
        "messaging_product": "whatsapp",
        "to": phone,
        "type": "template",
        "template": {
            "name": template_name,
            "language": {"code": language_code},
            "components": components
        }
    }
    response = requests.post(url, headers=headers, json=payload)
    return response.json()

# ================================
# Quick Test / Standalone Usage
# ================================

if __name__ == "__main__":
    # Example: Run registration directly
    # Replace with your actual OTP
    OTP_CODE = input("Enter 6-digit OTP: ").strip()
    METHOD = input("Verification method (SMS/VOICE) [default: SMS]: ").strip() or "SMS"

    if len(OTP_CODE) == 6 and OTP_CODE.isdigit():
        result = register_phone_number(OTP_CODE, METHOD)
        print("\n📋 Final Result:")
        print(result)
    else:
        print("❌ Invalid OTP. Please enter 6 digits.")