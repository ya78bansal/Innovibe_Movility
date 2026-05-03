"""
WhatsApp Chat Service - Store messages, contacts, and handle chat operations
"""
import json
import os
from datetime import datetime
from typing import List, Dict, Optional

# Storage paths
CHAT_DIR = "storage/chat"
CONTACTS_FILE = os.path.join(CHAT_DIR, "contacts.json")
MESSAGES_FILE = os.path.join(CHAT_DIR, "messages.json")
TEMPLATES_FILE = os.path.join(CHAT_DIR, "templates.json")
CAMPAIGNS_FILE = os.path.join(CHAT_DIR, "campaigns.json")

# Ensure directories exist
os.makedirs(CHAT_DIR, exist_ok=True)


def load_json(file_path: str, default=None):
    """Load JSON file or return default if not exists"""
    if default is None:
        default = []
    if not os.path.exists(file_path):
        return default
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return default


def save_json(file_path: str, data):
    """Save data to JSON file"""
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)


# ================================
# CONTACTS
# ================================

def get_all_contacts() -> List[Dict]:
    """Get all saved contacts"""
    return load_json(CONTACTS_FILE, [])


def get_contact_by_phone(phone: str) -> Optional[Dict]:
    """Get contact by phone number"""
    contacts = get_all_contacts()
    for contact in contacts:
        if contact.get("phone") == phone:
            return contact
    return None


def save_contact(name: str, phone: str, email: str = "", tags: List[str] = None) -> Dict:
    """Save a new contact or update existing"""
    if tags is None:
        tags = []
    
    contacts = get_all_contacts()
    
    # Check if contact exists
    for contact in contacts:
        if contact.get("phone") == phone:
            # Update existing
            contact["name"] = name
            if email:
                contact["email"] = email
            if tags:
                contact["tags"] = tags
            contact["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            save_json(CONTACTS_FILE, contacts)
            return contact
    
    # Create new contact
    new_contact = {
        "id": f"CONT-{len(contacts)+1:04d}",
        "name": name,
        "phone": phone,
        "email": email,
        "tags": tags,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
    contacts.append(new_contact)
    save_json(CONTACTS_FILE, contacts)
    return new_contact


def delete_contact(phone: str) -> bool:
    """Delete contact by phone"""
    contacts = get_all_contacts()
    original_len = len(contacts)
    contacts = [c for c in contacts if c.get("phone") != phone]
    if len(contacts) < original_len:
        save_json(CONTACTS_FILE, contacts)
        return True
    return False


def import_contacts_from_bookings():
    """Import contacts from existing bookings"""
    try:
        bookings_file = "storage/bookings.json"
        if not os.path.exists(bookings_file):
            return
        
        bookings = load_json(bookings_file, [])
        imported = 0
        
        for booking in bookings:
            phone = booking.get("phone")
            name = booking.get("customer_name", "Unknown")
            city = booking.get("city", "")
            
            if phone:
                existing = get_contact_by_phone(phone)
                if not existing:
                    save_contact(
                        name=name,
                        phone=phone,
                        tags=["from_booking", city] if city else ["from_booking"]
                    )
                    imported += 1
        
        return imported
    except Exception as e:
        print(f"Error importing contacts: {e}")
        return 0


# ================================
# MESSAGES
# ================================

def get_all_messages() -> List[Dict]:
    """Get all messages"""
    return load_json(MESSAGES_FILE, [])


def get_messages_for_contact(phone: str) -> List[Dict]:
    """Get all messages for a specific contact"""
    messages = get_all_messages()
    return [m for m in messages if m.get("phone") == phone]


def get_chat_list() -> List[Dict]:
    """Get list of all chats (unique contacts with last message)"""
    messages = get_all_messages()
    contacts = get_all_contacts()
    
    # Create a map of phone to contact info
    contact_map = {c["phone"]: c for c in contacts}
    
    # Group messages by phone
    phone_messages = {}
    for msg in messages:
        phone = msg.get("phone")
        if phone not in phone_messages:
            phone_messages[phone] = []
        phone_messages[phone].append(msg)
    
    # Create chat list
    chats = []
    for phone, msgs in phone_messages.items():
        # Sort by timestamp
        msgs.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
        last_msg = msgs[0]
        
        contact = contact_map.get(phone, {})
        unread_count = len([m for m in msgs if m.get("direction") == "incoming" and not m.get("read", False)])
        
        chats.append({
            "phone": phone,
            "name": contact.get("name", phone),
            "last_message": last_msg.get("content", "")[:50] + "..." if len(last_msg.get("content", "")) > 50 else last_msg.get("content", ""),
            "last_message_time": last_msg.get("timestamp"),
            "unread_count": unread_count,
            "tags": contact.get("tags", []),
            "message_count": len(msgs)
        })
    
    # Sort by last message time
    chats.sort(key=lambda x: x.get("last_message_time", ""), reverse=True)
    return chats


def save_message(phone: str, content: str, direction: str = "incoming", message_type: str = "text", media_url: str = None, status: str = "delivered") -> Dict:
    """Save a message"""
    messages = get_all_messages()
    
    message = {
        "id": f"MSG-{len(messages)+1:06d}",
        "phone": phone,
        "content": content,
        "direction": direction,  # "incoming" or "outgoing"
        "type": message_type,  # "text", "image", "pdf", "template"
        "media_url": media_url,
        "status": status,  # "sent", "delivered", "read", "failed"
        "read": False,
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
    
    messages.append(message)
    save_json(MESSAGES_FILE, messages)
    
    # Auto-create contact if not exists
    if not get_contact_by_phone(phone):
        save_contact(name=phone, phone=phone, tags=["auto_created"])
    
    return message


def mark_messages_read(phone: str):
    """Mark all messages from a contact as read"""
    messages = get_all_messages()
    updated = False
    
    for msg in messages:
        if msg.get("phone") == phone and msg.get("direction") == "incoming":
            msg["read"] = True
            updated = True
    
    if updated:
        save_json(MESSAGES_FILE, messages)


def update_message_status(message_id: str, status: str):
    """Update message delivery status"""
    messages = get_all_messages()
    
    for msg in messages:
        if msg.get("id") == message_id:
            msg["status"] = status
            save_json(MESSAGES_FILE, messages)
            return True
    return False


# ================================
# TEMPLATES
# ================================

def get_all_templates() -> List[Dict]:
    """Get all message templates"""
    default_templates = [
        {
            "id": "welcome",
            "name": "Welcome Message",
            "content": "Hello {{name}}! Welcome to InnoVibe Care.EV. How can we help you today? 🚗⚡",
            "category": "greeting",
            "variables": ["name"]
        },
        {
            "id": "service_reminder",
            "name": "Service Reminder",
            "content": "Hi {{name}}, this is a reminder for your EV service scheduled on {{date}} at {{time}}. Your booking ID: {{booking_id}}",
            "category": "reminder",
            "variables": ["name", "date", "time", "booking_id"]
        },
        {
            "id": "offer",
            "name": "Special Offer",
            "content": "🎉 Hi {{name}}! We have a special offer for you: {{offer_details}}. Valid till {{validity}}. Book now!",
            "category": "promotion",
            "variables": ["name", "offer_details", "validity"]
        },
        {
            "id": "follow_up",
            "name": "Follow Up",
            "content": "Hi {{name}}, how was your experience with our service? We'd love to hear your feedback! 🌟",
            "category": "feedback",
            "variables": ["name"]
        },
        {
            "id": "payment_link",
            "name": "Payment Link",
            "content": "Hi {{name}}, please complete your payment of ₹{{amount}} for {{service}}. Click here to pay: {{payment_link}}",
            "category": "payment",
            "variables": ["name", "amount", "service", "payment_link"]
        }
    ]
    
    templates = load_json(TEMPLATES_FILE, [])
    if not templates:
        templates = default_templates
        save_json(TEMPLATES_FILE, templates)
    return templates


def get_template(template_id: str) -> Optional[Dict]:
    """Get template by ID"""
    templates = get_all_templates()
    for t in templates:
        if t.get("id") == template_id:
            return t
    return None


def save_template(name: str, content: str, category: str = "custom", variables: List[str] = None) -> Dict:
    """Save a new template"""
    if variables is None:
        variables = []
    
    templates = get_all_templates()
    
    new_template = {
        "id": f"temp_{len(templates)+1}",
        "name": name,
        "content": content,
        "category": category,
        "variables": variables,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
    
    templates.append(new_template)
    save_json(TEMPLATES_FILE, templates)
    return new_template


def delete_template(template_id: str) -> bool:
    """Delete template by ID"""
    templates = get_all_templates()
    original_len = len(templates)
    templates = [t for t in templates if t.get("id") != template_id]
    if len(templates) < original_len:
        save_json(TEMPLATES_FILE, templates)
        return True
    return False


def render_template(template_id: str, variables: Dict) -> str:
    """Render template with variables"""
    template = get_template(template_id)
    if not template:
        return ""
    
    content = template.get("content", "")
    for key, value in variables.items():
        content = content.replace(f"{{{{{key}}}}}", str(value))
    
    return content


# ================================
# CAMPAIGNS
# ================================

def get_all_campaigns() -> List[Dict]:
    """Get all campaigns"""
    return load_json(CAMPAIGNS_FILE, [])


def create_campaign(name: str, template_id: str, target_tags: List[str] = None, scheduled_time: str = None) -> Dict:
    """Create a new campaign"""
    if target_tags is None:
        target_tags = []
    
    campaigns = get_all_campaigns()
    
    campaign = {
        "id": f"CAMP-{len(campaigns)+1:04d}",
        "name": name,
        "template_id": template_id,
        "target_tags": target_tags,
        "scheduled_time": scheduled_time,
        "status": "scheduled",  # scheduled, running, completed, failed
        "total_contacts": 0,
        "sent_count": 0,
        "delivered_count": 0,
        "failed_count": 0,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "started_at": None,
        "completed_at": None
    }
    
    campaigns.append(campaign)
    save_json(CAMPAIGNS_FILE, campaigns)
    return campaign


def update_campaign_status(campaign_id: str, status: str, stats: Dict = None):
    """Update campaign status"""
    campaigns = get_all_campaigns()
    
    for camp in campaigns:
        if camp.get("id") == campaign_id:
            camp["status"] = status
            if stats:
                for key, value in stats.items():
                    camp[key] = value
            if status == "running" and not camp.get("started_at"):
                camp["started_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            if status in ["completed", "failed"]:
                camp["completed_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            save_json(CAMPAIGNS_FILE, campaigns)
            return True
    return False


def delete_campaign(campaign_id: str) -> bool:
    """Delete campaign by ID"""
    campaigns = get_all_campaigns()
    original_len = len(campaigns)
    campaigns = [c for c in campaigns if c.get("id") != campaign_id]
    if len(campaigns) < original_len:
        save_json(CAMPAIGNS_FILE, campaigns)
        return True
    return False


def get_campaign_targets(campaign: Dict) -> List[Dict]:
    """Get contacts matching campaign target criteria"""
    contacts = get_all_contacts()
    target_tags = campaign.get("target_tags", [])
    
    if not target_tags:
        return contacts
    
    # Filter by tags
    targets = []
    for contact in contacts:
        contact_tags = contact.get("tags", [])
        if any(tag in contact_tags for tag in target_tags):
            targets.append(contact)
    
    return targets


# ================================
# STATS
# ================================

def get_chat_stats() -> Dict:
    """Get chat statistics"""
    messages = get_all_messages()
    contacts = get_all_contacts()
    campaigns = get_all_campaigns()
    
    total_messages = len(messages)
    incoming = len([m for m in messages if m.get("direction") == "incoming"])
    outgoing = len([m for m in messages if m.get("direction") == "outgoing"])
    
    # Messages today
    today = datetime.now().strftime("%Y-%m-%d")
    today_messages = len([m for m in messages if m.get("timestamp", "").startswith(today)])
    
    # Unread count
    unread = len([m for m in messages if m.get("direction") == "incoming" and not m.get("read", False)])
    
    return {
        "total_contacts": len(contacts),
        "total_messages": total_messages,
        "incoming_messages": incoming,
        "outgoing_messages": outgoing,
        "today_messages": today_messages,
        "unread_messages": unread,
        "active_campaigns": len([c for c in campaigns if c.get("status") in ["scheduled", "running"]]),
        "completed_campaigns": len([c for c in campaigns if c.get("status") == "completed"])
    }
