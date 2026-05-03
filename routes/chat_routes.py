"""
Chat Routes - API endpoints for WhatsApp Chat functionality
"""
from fastapi import APIRouter, Request, Form, UploadFile, File
from fastapi.responses import JSONResponse
from typing import List, Optional
import os
import requests
from services.chat_service import (
    get_all_contacts, get_contact_by_phone, save_contact, delete_contact,
    get_all_messages, get_messages_for_contact, get_chat_list, save_message,
    mark_messages_read, update_message_status,
    get_all_templates, get_template, save_template, delete_template, render_template,
    get_all_campaigns, create_campaign, update_campaign_status, delete_campaign,
    get_campaign_targets, get_chat_stats, import_contacts_from_bookings
)

router = APIRouter(prefix="/api/chat", tags=["chat"])

# WhatsApp API credentials
ACCESS_TOKEN = os.getenv("WHATSAPP_ACCESS_TOKEN")
PHONE_NUMBER_ID = os.getenv("WHATSAPP_PHONE_NUMBER_ID")
GRAPH_URL = f"https://graph.facebook.com/v22.0/{PHONE_NUMBER_ID}/messages"


# ================================
# CONTACTS
# ================================

@router.get("/contacts")
async def api_get_contacts():
    """Get all contacts"""
    contacts = get_all_contacts()
    return JSONResponse({"contacts": contacts})


@router.post("/contacts")
async def api_create_contact(request: Request):
    """Create a new contact"""
    content_type = request.headers.get("content-type", "")
    if "application/json" in content_type:
        body = await request.json()
        name = body.get("name", "")
        phone = body.get("phone", "")
        email = body.get("email", "")
        tags = body.get("tags", [])
    else:
        form = await request.form()
        name = form.get("name", "")
        phone = form.get("phone", "")
        email = form.get("email", "")
        tags = form.get("tags", "")

    if not name or not phone:
        return JSONResponse(
            {"success": False, "error": "Name and phone are required"},
            status_code=400
        )

    # Clean phone number
    phone = str(phone).replace(" ", "").replace("-", "")
    if not phone.startswith("+"):
        phone = "+" + phone

    if isinstance(tags, list):
        tag_list = [str(t).strip() for t in tags if str(t).strip()]
    elif isinstance(tags, str):
        tag_list = [t.strip() for t in tags.replace(";", ",").split(",") if t.strip()]
    else:
        tag_list = []
    
    contact = save_contact(name=name, phone=phone, email=email, tags=tag_list)
    return JSONResponse({"success": True, "contact": contact})


@router.delete("/contacts/{phone}")
async def api_delete_contact(phone: str):
    """Delete a contact"""
    success = delete_contact(phone)
    return JSONResponse({"success": success})


@router.post("/contacts/import")
async def api_import_contacts():
    """Import contacts from bookings"""
    count = import_contacts_from_bookings()
    return JSONResponse({"success": True, "imported": count})


# ================================
# MESSAGES & CHATS
# ================================

@router.get("/chats")
async def api_get_chats():
    """Get list of all chats"""
    chats = get_chat_list()
    return JSONResponse({"chats": chats})


@router.get("/messages/{phone}")
async def api_get_messages(phone: str):
    """Get messages for a specific contact"""
    messages = get_messages_for_contact(phone)
    contact = get_contact_by_phone(phone)
    
    # Mark as read
    mark_messages_read(phone)
    
    return JSONResponse({
        "messages": messages,
        "contact": contact or {"name": phone, "phone": phone}
    })


@router.post("/messages/read/{phone}")
async def api_mark_read(phone: str):
    """Mark messages as read"""
    mark_messages_read(phone)
    return JSONResponse({"success": True})


# ================================
# SEND MESSAGES
# ================================

@router.post("/send/text")
async def api_send_text(
    phone: str = Form(...),
    message: str = Form(...)
):
    """Send text message via WhatsApp API"""
    try:
        # Clean phone number
        phone_clean = phone.replace("+", "").replace(" ", "").replace("-", "")
        
        headers = {
            "Authorization": f"Bearer {ACCESS_TOKEN}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "messaging_product": "whatsapp",
            "to": phone_clean,
            "type": "text",
            "text": {"body": message}
        }
        
        response = requests.post(GRAPH_URL, headers=headers, json=payload, timeout=30)
        
        if response.status_code in [200, 201]:
            result = response.json()
            # Save to our database
            saved_msg = save_message(
                phone=phone,
                content=message,
                direction="outgoing",
                message_type="text",
                status="sent"
            )
            
            return JSONResponse({
                "success": True,
                "message_id": result.get("messages", [{}])[0].get("id"),
                "saved_message": saved_msg
            })
        else:
            # Save failed message
            save_message(
                phone=phone,
                content=message,
                direction="outgoing",
                message_type="text",
                status="failed"
            )
            return JSONResponse({
                "success": False,
                "error": response.text
            }, status_code=400)
            
    except Exception as e:
        return JSONResponse({
            "success": False,
            "error": str(e)
        }, status_code=500)


@router.post("/send/template")
async def api_send_template(
    phone: str = Form(...),
    template_id: str = Form(...),
    variables: str = Form("{}")
):
    """Send template message"""
    try:
        import json
        vars_dict = json.loads(variables)
        
        # Get and render template
        template = get_template(template_id)
        if not template:
            return JSONResponse({"success": False, "error": "Template not found"}, status_code=404)
        
        message = render_template(template_id, vars_dict)
        
        # Clean phone number
        phone_clean = phone.replace("+", "").replace(" ", "").replace("-", "")
        
        headers = {
            "Authorization": f"Bearer {ACCESS_TOKEN}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "messaging_product": "whatsapp",
            "to": phone_clean,
            "type": "text",
            "text": {"body": message}
        }
        
        response = requests.post(GRAPH_URL, headers=headers, json=payload, timeout=30)
        
        if response.status_code in [200, 201]:
            result = response.json()
            saved_msg = save_message(
                phone=phone,
                content=message,
                direction="outgoing",
                message_type="template",
                status="sent"
            )
            
            return JSONResponse({
                "success": True,
                "message_id": result.get("messages", [{}])[0].get("id"),
                "saved_message": saved_msg
            })
        else:
            return JSONResponse({
                "success": False,
                "error": response.text
            }, status_code=400)
            
    except Exception as e:
        return JSONResponse({
            "success": False,
            "error": str(e)
        }, status_code=500)

@router.get("/meta-templates")
async def get_meta_templates():
    try:
        from whatsapp_sender import get_approved_templates
        templates = get_approved_templates()
        return {"success": True, "templates": templates}
    except Exception as e:
        return {"success": False, "error": str(e), "templates": []}

@router.post("/send-template")
async def send_template_endpoint(request: Request):
    try:
        body = await request.json()
        phone = body.get("phone")
        template_name = body.get("template_name")
        language_code = body.get("language_code", "en")
        parameters = body.get("parameters", [])
        
        from whatsapp_sender import send_template_message
        result = send_template_message(phone, template_name, language_code, parameters)
        
        if result.get("messages"):
            return {"success": True, "result": result}
        else:
            return {"success": False, "error": result.get("error", {}).get("message", "Unknown error"), "raw": result}
    except Exception as e:
        return {"success": False, "error": str(e)}


# ================================
# TEMPLATES
# ================================

@router.get("/templates")
async def api_get_templates():
    """Get all templates"""
    templates = get_all_templates()
    return JSONResponse({"templates": templates})


@router.post("/templates")
async def api_create_template(
    name: str = Form(...),
    content: str = Form(...),
    category: str = Form("custom"),
    variables: str = Form("")
):
    """Create a new template"""
    var_list = [v.strip() for v in variables.split(",") if v.strip()]
    template = save_template(name=name, content=content, category=category, variables=var_list)
    return JSONResponse({"success": True, "template": template})


@router.delete("/templates/{template_id}")
async def api_delete_template(template_id: str):
    """Delete a template"""
    success = delete_template(template_id)
    return JSONResponse({"success": success})


# ================================
# CAMPAIGNS
# ================================

@router.get("/campaigns")
async def api_get_campaigns():
    """Get all campaigns"""
    campaigns = get_all_campaigns()
    return JSONResponse({"campaigns": campaigns})


@router.post("/campaigns")
async def api_create_campaign(
    name: str = Form(...),
    template_id: str = Form(...),
    target_tags: str = Form(""),
    scheduled_time: Optional[str] = Form(None)
):
    """Create a new campaign"""
    tags_list = [t.strip() for t in target_tags.split(",") if t.strip()]
    campaign = create_campaign(name=name, template_id=template_id, target_tags=tags_list, scheduled_time=scheduled_time)
    return JSONResponse({"success": True, "campaign": campaign})


@router.post("/campaigns/{campaign_id}/send")
async def api_send_campaign(campaign_id: str):
    """Execute campaign - send to all targets"""
    try:
        campaigns = get_all_campaigns()
        campaign = None
        for c in campaigns:
            if c.get("id") == campaign_id:
                campaign = c
                break
        
        if not campaign:
            return JSONResponse({"success": False, "error": "Campaign not found"}, status_code=404)
        
        # Get template
        template = get_template(campaign.get("template_id"))
        if not template:
            return JSONResponse({"success": False, "error": "Template not found"}, status_code=404)
        
        # Get targets
        targets = get_campaign_targets(campaign)
        
        if not targets:
            return JSONResponse({"success": False, "error": "No target contacts found"}, status_code=400)
        
        # Update status to running
        update_campaign_status(campaign_id, "running", {"total_contacts": len(targets)})
        
        sent_count = 0
        failed_count = 0
        
        headers = {
            "Authorization": f"Bearer {ACCESS_TOKEN}",
            "Content-Type": "application/json"
        }
        
        # Send to each target
        for contact in targets:
            try:
                phone = contact.get("phone", "")
                name = contact.get("name", "User")
                
                # Render template with contact data
                variables = {"name": name}
                message = render_template(campaign.get("template_id"), variables)
                
                # Clean phone
                phone_clean = phone.replace("+", "").replace(" ", "").replace("-", "")
                
                payload = {
                    "messaging_product": "whatsapp",
                    "to": phone_clean,
                    "type": "text",
                    "text": {"body": message}
                }
                
                response = requests.post(GRAPH_URL, headers=headers, json=payload, timeout=30)
                
                if response.status_code in [200, 201]:
                    save_message(
                        phone=phone,
                        content=message,
                        direction="outgoing",
                        message_type="campaign",
                        status="sent"
                    )
                    sent_count += 1
                else:
                    failed_count += 1
                    
            except Exception as e:
                print(f"Error sending to {contact}: {e}")
                failed_count += 1
        
        # Update campaign status
        update_campaign_status(campaign_id, "completed", {
            "sent_count": sent_count,
            "failed_count": failed_count
        })
        
        return JSONResponse({
            "success": True,
            "sent": sent_count,
            "failed": failed_count,
            "total": len(targets)
        })
        
    except Exception as e:
        update_campaign_status(campaign_id, "failed")
        return JSONResponse({
            "success": False,
            "error": str(e)
        }, status_code=500)


@router.delete("/campaigns/{campaign_id}")
async def api_delete_campaign(campaign_id: str):
    """Delete a campaign"""
    success = delete_campaign(campaign_id)
    return JSONResponse({"success": success})


# ================================
# EDIT CONTACT
# ================================

@router.put("/contacts/{phone}")
async def update_contact(phone: str, request: Request):
    try:
        from urllib.parse import unquote
        import json
        import os

        phone_decoded = unquote(phone)
        body = await request.json()
        
        contacts_file = os.path.join("storage", "chat", "contacts.json")

        if os.path.exists(contacts_file):
            with open(contacts_file, "r", encoding="utf-8") as f:
                data = json.load(f)
                contacts = data if isinstance(data, list) else data.get("contacts", [])
        else:
            return {"success": False, "error": "Contacts file not found"}
        
        updated = False
        for c in contacts:
            if c.get('phone') == phone_decoded:
                c['name'] = body.get('name', c.get('name'))
                c['tags'] = body.get('tags', c.get('tags', []))
                updated = True
                break
        
        if updated:
            save_data = contacts if isinstance(data, list) else {"contacts": contacts}
            with open(contacts_file, "w", encoding="utf-8") as f:
                json.dump(save_data, f, ensure_ascii=False, indent=2)
            return {"success": True, "phone": phone_decoded}
        else:
            return {"success": False, "error": "Contact not found"}
    except Exception as e:
        return {"success": False, "error": str(e)}

# ================================
# STATS
# ================================

@router.get("/stats")
async def api_get_stats():
    """Get chat statistics"""
    stats = get_chat_stats()
    return JSONResponse({"stats": stats})
