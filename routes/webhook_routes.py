from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse, PlainTextResponse
from services.flow_engine import process_user_message
from services.chat_service import save_message, save_contact
import json
import os

router = APIRouter()

VERIFY_TOKEN = os.getenv("WHATSAPP_VERIFY_TOKEN", "innovibe123")


# =========================
# META VERIFICATION
# =========================
@router.get("/webhook")
async def verify_webhook(request: Request):
    mode = request.query_params.get("hub.mode")
    token = request.query_params.get("hub.verify_token")
    challenge = request.query_params.get("hub.challenge")

    print("✅ VERIFY ROUTE HIT")

    if mode == "subscribe" and token == VERIFY_TOKEN:
        return PlainTextResponse(challenge)

    return PlainTextResponse("Verification failed", status_code=403)


# =========================
# INCOMING WHATSAPP
# =========================
@router.post("/webhook")
async def whatsapp_webhook(request: Request):
    print("✅ WEBHOOK MESSAGE HIT")

    data = await request.json()
    print(data)

    try:
        entry = data["entry"][0]
        changes = entry["changes"][0]
        value = changes["value"]

        # ✅ ignore status updates
        if "messages" not in value:
            print("ℹ️ Status webhook ignored")
            return JSONResponse({"status": "ignored"})

        message = value["messages"][0]
        phone = message.get("from")

        # ✅ ignore unsupported messages
        if message.get("type") == "unsupported":
            print("⚠️ Unsupported message ignored")
            return JSONResponse({"status": "ignored"})

        user_message = None

        # text
        if message.get("type") == "text":
            user_message = message["text"]["body"]

        # interactive replies
        elif message.get("type") == "interactive":
            interactive = message["interactive"]

            if interactive["type"] == "button_reply":
                user_message = interactive["button_reply"]["id"]

            elif interactive["type"] == "list_reply":
                user_message = interactive["list_reply"]["id"]

            elif interactive["type"] == "nfm_reply":
                response_json = interactive["nfm_reply"].get("response_json", "{}")
                response_data = json.loads(response_json)
                user_message = response_data.get("selected_time")

        # WhatsApp live location pin
        elif message.get("type") == "location":
            lat = message["location"]["latitude"]
            lng = message["location"]["longitude"]
            maps_link = f"https://maps.google.com/?q={lat},{lng}"
            user_message = maps_link

            # Save incoming location to chat
            save_message(
                phone=phone,
                content=f"[Location] {maps_link}",
                direction="incoming",
                message_type="location"
            )
            save_contact(phone=phone, name=phone)
            process_user_message(phone, maps_link, message_type="location")
            return JSONResponse({"status": "ok"})

        if not user_message:
            print("⚠️ Empty message ignored")
            return JSONResponse({"status": "ignored"})

        print("📩 Parsed:", user_message)

        # ✅ Save to chat database for inbox
        save_message(
            phone=phone,
            content=user_message,
            direction="incoming",
            message_type="text"
        )
        
        # ✅ Also process through flow engine for automation
        process_user_message(phone, user_message)

    except Exception as e:
        print("❌ Webhook Error:", str(e))

    return JSONResponse({"status": "ok"})
