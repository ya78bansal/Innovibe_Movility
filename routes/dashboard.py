"""
Admin Dashboard Router for InnoVibe Mobility EVCare
Provides admin panel with dashboard, bookings, and technicians management
"""

from fastapi import APIRouter, Request, Body, Form, UploadFile, File
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
import json
import os
import shutil
from datetime import datetime
import sys

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from services.whatsapp_service import send_text_message
from services.chat_service import (
    get_all_contacts, get_chat_list, get_all_templates, 
    get_all_campaigns, get_chat_stats, import_contacts_from_bookings
)
from sheets_reader import read_sheet

router = APIRouter(prefix="/dashboard", tags=["dashboard"])
templates = Jinja2Templates(directory="templates")

# File paths
BOOKING_FILE = "storage/bookings.json"
TECHNICIAN_FILE = "storage/technicians.json"
USERS_FILE = "data/users.json"
STATUS_FILE = "storage/status.json"

# ---------------- AUTH HELPER ----------------
def require_login(request: Request):
    return bool(request.session.get("user"))

def get_current_user(request: Request):
    return request.session.get("user", "Admin")

# ---------------- DATA HELPERS ----------------
def load_bookings():
    if not os.path.exists(BOOKING_FILE):
        return []
    with open(BOOKING_FILE, "r") as f:
        return json.load(f)

def save_bookings(bookings):
    with open(BOOKING_FILE, "w") as f:
        json.dump(bookings, f, indent=4)

def load_technicians():
    if not os.path.exists(TECHNICIAN_FILE):
        return []
    with open(TECHNICIAN_FILE, "r") as f:
        return json.load(f)

def save_technicians(technicians):
    with open(TECHNICIAN_FILE, "w") as f:
        json.dump(technicians, f, indent=4)

def load_users():
    if not os.path.exists(USERS_FILE):
        return {}
    with open(USERS_FILE, "r") as f:
        return json.load(f)

def load_status():
    if not os.path.exists(STATUS_FILE):
        return {}
    with open(STATUS_FILE, "r") as f:
        return json.load(f)

# ---------------- CUSTOMER DATA FROM SHEET ----------------
_sheet_cache = None
_sheet_cache_time = None

def get_sheet_data():
    """Fetch raw form data from Google Sheet with caching"""
    global _sheet_cache, _sheet_cache_time
    
    # Check if cache is valid (5 minutes)
    import time
    if _sheet_cache and _sheet_cache_time and (time.time() - _sheet_cache_time < 300):
        return _sheet_cache
    
    try:
        data = read_sheet("RAW_FORM_DATA")
        if not data or len(data) < 2:
            return []
        
        headers = data[0]
        rows = data[1:]
        _sheet_cache = [dict(zip(headers, row)) for row in rows]
        _sheet_cache_time = time.time()
        return _sheet_cache
    except Exception as e:
        print(f"Error reading sheet: {e}")
        return []

def get_customer_name_from_sheet(phone: str) -> str:
    """Find customer name from Google Sheet by phone number"""
    if not phone:
        return None
    
    # Clean phone number
    clean_phone = phone[-10:] if len(phone) > 10 else phone
    
    records = get_sheet_data()
    
    for record in records:
        # Check various phone fields
        for phone_key in ["Customer Mobile Number", "Mobile Number", "Phone Number"]:
            sheet_phone = str(record.get(phone_key, "")).strip()
            sheet_clean = sheet_phone[-10:] if len(sheet_phone) > 10 else sheet_phone
            
            if sheet_clean == clean_phone:
                # Found matching phone, get customer name
                for name_key in ["Customer Full Name", "Customer Name", "Full Name", "Name"]:
                    name = record.get(name_key, "").strip()
                    if name:
                        return name
    
    return None

# ---------------- USER NAME LOOKUP ----------------
def get_user_name_by_phone(phone: str, users_dict: dict) -> str:
    """Find user name by phone number from users data"""
    # Clean the phone number (remove country code)
    clean_phone = phone[-10:] if len(phone) > 10 else phone
    
    # Search through users dict
    for username, user_data in users_dict.items():
        if isinstance(user_data, dict):
            user_phone = str(user_data.get("phone", ""))
            if user_phone.endswith(clean_phone) or clean_phone in user_phone:
                return user_data.get("name", username)
        # If user_data is just password string (old format), use username
    
    # Return None if not found (will use fallback)
    return None

def extract_booking_number(booking_id: str) -> str:
    """Extract numeric part from booking ID like INV-BK-0001 -> 1"""
    try:
        # Remove prefix and leading zeros
        parts = booking_id.split("-")
        if len(parts) >= 2:
            num_part = parts[-1]
            return str(int(num_part))  # Remove leading zeros
        return booking_id
    except:
        return booking_id

# Status mapping for display
STATUS_DISPLAY_MAP = {
    "PENDING": "Booking Created",
    "ACCEPTED": "Booking Accepted",
    "REJECTED": "Quotation Rejected",
    "TECH_ASSIGNED": "Technician Assigned",
    "TECH_VISITED": "Technician Visited",
    "READY_FOR_PICKUP": "Ready for Pickup",
    "COMPLETED": "Completed"
}

STATUS_COLORS = {
    "Booking Created": "#F59E0B",
    "Booking Accepted": "#3B82F6",
    "Quotation Rejected": "#EF4444",
    "Technician Assigned": "#22C55E",
    "Technician Visited": "#8B5CF6",
    "Ready for Pickup": "#14B8A6",
    "Completed": "#22C55E"
}

PAYMENT_STATUS_COLORS = {
    "success": "#22C55E",
    "pending": "#F59E0B",
    "failed": "#EF4444"
}

# ---------------- MAIN DASHBOARD ROUTE ----------------
@router.get("/", response_class=HTMLResponse)
async def dashboard(request: Request, tab: str = "dashboard"):
    if not require_login(request):
        return RedirectResponse("/", status_code=302)
    
    # Load all data
    bookings = load_bookings()
    technicians = load_technicians()
    users = load_users()
    status_data = load_status()
    
    # Get current user info
    current_user = get_current_user(request)
    user_info = users.get(current_user, {})
    
    # Calculate summary stats
    total_bookings = len(bookings)
    total_technicians = len(technicians)
    total_customers = len(set(b.get("phone", "") for b in bookings))
    
    # For vendor bookings, we'll use all bookings as "vendor bookings" for now
    # In a multi-vendor setup, this would filter by vendor_id
    total_vendor_bookings = total_bookings
    
    # Stats for PDF diagnostic section
    total_pdfs = len(status_data)
    sent_pdfs = sum(1 for s in status_data.values() if s.get("sent_customer") and s.get("sent_technician"))
    pending_pdfs = total_pdfs - sent_pdfs
    
    # Process bookings for display
    processed_bookings = []
    for idx, booking in enumerate(bookings, 1):
        status_key = booking.get("status", "PENDING")
        display_status = STATUS_DISPLAY_MAP.get(status_key, status_key.replace("_", " ").title())
        
        # Check if booking came from WhatsApp (phone starts with country code)
        phone = booking.get("phone", "")
        is_whatsapp = phone.startswith("91") or len(phone) > 10
        
        # Format booking date from created_at or slot
        created_at = booking.get("created_at", "")
        slot = booking.get("slot", "")
        
        # Get user name from booking data (saved during WhatsApp flow)
        user_name = booking.get("customer_name", booking.get("user_name", f"User {idx}"))
        
        # Extract numeric booking ID
        booking_id = booking.get("booking_id", "")
        booking_number = extract_booking_number(booking_id)
        
        processed_bookings.append({
            "s_no": idx,
            "booking_id": booking_id,
            "booking_number": booking_number,
            "user_name": user_name,
            "phone": phone[-10:] if len(phone) > 10 else phone,
            "is_whatsapp": is_whatsapp,
            "payment_status": booking.get("payment_status", "success"),
            "status": display_status,
            "status_color": STATUS_COLORS.get(display_status, "#6B7280"),
            "about": booking.get("service_type", "Battery Diagnostics"),
            # Format booking date from created_at (actual booking creation date) - show only date
            "booking_date": created_at.split(" ")[0] if created_at else "N/A",
            "slot": slot,
            "vehicle": booking.get("vehicle", "Ola S1"),
            "city": booking.get("city", ""),
            "technician": booking.get("technician", ""),
            "technician_phone": booking.get("technician_phone", ""),
            "raw_status": status_key,
            "issue": booking.get("issue", booking.get("service_type", "General Service"))
        })
    
    # Sort bookings by date (newest first)
    processed_bookings.reverse()
    
    # Recent bookings (last 10)
    recent_bookings = processed_bookings[:10]
    
    # Process technicians for display
    processed_technicians = []
    for idx, tech in enumerate(technicians, 1):
        processed_technicians.append({
            "s_no": idx,
            "name": tech.get("name", ""),
            "phone": tech.get("phone", ""),
            "city": tech.get("city", ""),
            "status": tech.get("status", "Active"),
            "photo": tech.get("photo", "")
        })
    
    # Load chat data for campaign tab
    chat_data = {}
    if tab == "campaign":
        # Import contacts from bookings if needed
        import_contacts_from_bookings()
        
        chat_data = {
            "contacts": get_all_contacts(),
            "chats": get_chat_list(),
            "templates": get_all_templates(),
            "campaigns": get_all_campaigns(),
            "chat_stats": get_chat_stats()
        }
    
    return templates.TemplateResponse("dashboard.html", {
        "request": request,
        "tab": tab,
        "user": {
            "name": user_info.get("name", current_user),
            "email": user_info.get("email", f"{current_user}@innovibe.com"),
            "role": "Super Admin"
        },
        "stats": {
            "total_bookings": total_bookings,
            "vendor_bookings": total_vendor_bookings,
            "technicians": total_technicians,
            "customers": total_customers,
            "total_pdfs": total_pdfs,
            "sent_pdfs": sent_pdfs,
            "pending_pdfs": pending_pdfs
        },
        "bookings": processed_bookings,
        "recent_bookings": recent_bookings,
        "technicians": processed_technicians,
        "chat_data": chat_data
    })

# ---------------- API ENDPOINTS FOR BOOKING ACTIONS ----------------
@router.post("/api/bookings/{booking_id}/accept")
async def accept_booking(booking_id: str, request: Request):
    if not require_login(request):
        return JSONResponse(status_code=401, content={"error": "Not authenticated"})
    
    bookings = load_bookings()
    for booking in bookings:
        if booking.get("booking_id") == booking_id:
            booking["status"] = "ACCEPTED"
            break
    
    save_bookings(bookings)
    return {"success": True, "message": "Booking accepted"}

@router.post("/api/bookings/{booking_id}/reject")
async def reject_booking(booking_id: str, request: Request):
    if not require_login(request):
        return JSONResponse(status_code=401, content={"error": "Not authenticated"})
    
    bookings = load_bookings()
    for booking in bookings:
        if booking.get("booking_id") == booking_id:
            booking["status"] = "REJECTED"
            break
    
    save_bookings(bookings)
    return {"success": True, "message": "Booking rejected"}

@router.post("/api/bookings/{booking_id}/assign-technician")
async def assign_technician_api(booking_id: str, request: Request, payload: dict = Body(...)):
    if not require_login(request):
        return JSONResponse(status_code=401, content={"error": "Not authenticated"})
    
    tech_name = payload.get("technician_name", "")
    
    bookings = load_bookings()
    technicians = load_technicians()
    
    # Find technician details
    tech_phone = ""
    assigned_technician = None
    for tech in technicians:
        if tech.get("name") == tech_name:
            tech_phone = tech.get("phone", "")
            assigned_technician = tech
            break
    
    customer_phone = ""
    assigned_booking = None
    for booking in bookings:
        if booking.get("booking_id") == booking_id:
            booking["status"] = "TECH_ASSIGNED"
            booking["technician"] = tech_name
            booking["technician_phone"] = tech_phone
            customer_phone = booking.get("phone", "")
            assigned_booking = booking
            break
    
    save_bookings(bookings)
    
    # Send WhatsApp notification to customer
    if customer_phone:
        try:
            message = f"Your technician {tech_name} has been assigned to your booking {booking_id}. They will contact you shortly."
            send_text_message(customer_phone, message)
        except Exception as e:
            print(f"Failed to send WhatsApp notification: {e}")

    # Send WhatsApp notification to technician
    if assigned_technician and tech_phone and assigned_booking:
        try:
            tech_phone_clean = str(tech_phone).replace("+", "").replace(" ", "")
            customer_name = assigned_booking.get(
                "customer_name",
                assigned_booking.get("user_name", "Customer")
            )
            customer_phone_value = assigned_booking.get(
                "customer_phone",
                assigned_booking.get("phone", assigned_booking.get("mobile", "N/A"))
            )
            service_type = assigned_booking.get(
                "service_type",
                assigned_booking.get("service", "Service")
            )
            location = assigned_booking.get(
                "location",
                assigned_booking.get("city", "N/A")
            )
            # Format service_date as "26 May 2026"
            raw_date = assigned_booking.get("service_date", "")
            try:
                from datetime import datetime as _dt
                formatted_service_date = _dt.strptime(raw_date, "%Y-%m-%d").strftime("%d %b %Y")
            except Exception:
                formatted_service_date = raw_date or "N/A"
            # Get timeslot (use timeslot first, fallback to slot)
            service_timeslot = assigned_booking.get("timeslot", assigned_booking.get("slot", "N/A"))
            # Use customer_location (maps link or typed address) if available, else city
            customer_location = assigned_booking.get("customer_location", "").strip()
            if customer_location:
                location_line = f"📍 Customer Location: {customer_location}"
            else:
                location_line = f"🏙️ City: {assigned_booking.get('city', location)}"
            message = (
                f"🔧 New Assignment - InnoVibe Care.EV\n\n"
                f"Hi {assigned_technician.get('name', 'Technician')},\n"
                f"You have been assigned a new service request.\n\n"
                f"📋 Booking ID: {assigned_booking.get('booking_id', booking_id)}\n"
                f"👤 Customer: {customer_name}\n"
                f"📞 Phone: {customer_phone_value}\n"
                f"🔧 Service: {service_type}\n"
                f"{location_line}\n"
                f"📅 Date: {formatted_service_date}\n"
                f"⏰ Time: {service_timeslot}\n\n"
                f"Please contact the customer and confirm the appointment.\n"
                f"Team InnoVibe 🚀"
            )
            send_text_message(tech_phone_clean, message)
        except Exception as e:
            import logging
            logging.error(f"Failed to send technician WhatsApp: {e}")
    
    return {"success": True, "message": f"Technician {tech_name} assigned"}

# ---------------- API ENDPOINTS FOR TECHNICIAN MANAGEMENT ----------------
@router.post("/api/technicians")
async def create_technician(
    request: Request,
    name: str = Form(...),
    mobile: str = Form(...),
    city: str = Form(""),
    status: str = Form("Active"),
    photo: UploadFile = File(None)
):
    if not require_login(request):
        return JSONResponse(status_code=401, content={"error": "Not authenticated"})
    
    technicians = load_technicians()
    
    # Handle photo upload
    photo_filename = ""
    if photo and photo.filename:
        # Create uploads directory if not exists
        upload_dir = "static/uploads/technicians"
        os.makedirs(upload_dir, exist_ok=True)
        
        # Save file
        ext = os.path.splitext(photo.filename)[1]
        photo_filename = f"tech_{datetime.now().strftime('%Y%m%d%H%M%S')}{ext}"
        file_path = os.path.join(upload_dir, photo_filename)
        
        with open(file_path, "wb") as f:
            shutil.copyfileobj(photo.file, f)
        
        photo_filename = f"/static/uploads/technicians/{photo_filename}"
    
    # Create new technician
    new_tech = {
        "name": name,
        "phone": mobile,
        "city": city,
        "status": status,
        "photo": photo_filename,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }
    
    technicians.append(new_tech)
    save_technicians(technicians)
    
    return {"success": True, "technician": new_tech}

@router.post("/api/technicians/{name}/update")
async def update_technician(
    name: str,
    request: Request,
    mobile: str = Form(""),
    city: str = Form(""),
    status: str = Form("")
):
    if not require_login(request):
        return JSONResponse(status_code=401, content={"error": "Not authenticated"})
    
    technicians = load_technicians()
    
    for tech in technicians:
        if tech.get("name") == name:
            if mobile:
                tech["phone"] = mobile
            if city:
                tech["city"] = city
            if status:
                tech["status"] = status
            break
    
    save_technicians(technicians)
    return {"success": True}

@router.post("/api/technicians/{name}/delete")
async def delete_technician(name: str, request: Request):
    if not require_login(request):
        return JSONResponse(status_code=401, content={"error": "Not authenticated"})
    
    technicians = load_technicians()
    technicians = [t for t in technicians if t.get("name") != name]
    save_technicians(technicians)
    
    return {"success": True}

# ---------------- SEARCH API ----------------
@router.get("/api/search")
async def search_bookings(request: Request, q: str = ""):
    if not require_login(request):
        return JSONResponse(status_code=401, content={"error": "Not authenticated"})
    
    bookings = load_bookings()
    query = q.lower()
    
    results = []
    for booking in bookings:
        if (query in booking.get("booking_id", "").lower() or
            query in booking.get("phone", "").lower() or
            query in booking.get("city", "").lower() or
            query in booking.get("vehicle", "").lower()):
            results.append(booking)
    
    return {"results": results}

# ---------------- BOOKING DETAIL PAGE ----------------
@router.get("/bookings/{booking_id}", response_class=HTMLResponse)
async def booking_detail(request: Request, booking_id: str):
    if not require_login(request):
        return RedirectResponse("/", status_code=302)
    
    # Load all data
    bookings = load_bookings()
    technicians = load_technicians()
    users = load_users()
    
    # Find the booking
    booking = None
    for b in bookings:
        if b.get("booking_id") == booking_id:
            booking = b
            break
    
    if not booking:
        return RedirectResponse("/dashboard/?tab=bookings", status_code=302)
    
    # Get user info from booking data (saved during WhatsApp flow)
    phone = booking.get("phone", "")
    user_name = booking.get("customer_name", "Customer")
    
    # Get technician info
    tech_name = booking.get("technician", "")
    tech_phone = booking.get("technician_phone", "")
    tech_info = None
    for tech in technicians:
        if tech.get("name") == tech_name:
            tech_info = tech
            break
    
    # Process status display
    status_key = booking.get("status", "PENDING")
    display_status = STATUS_DISPLAY_MAP.get(status_key, status_key.replace("_", " ").title())
    status_color = STATUS_COLORS.get(display_status, "#6B7280")
    
    # Extract booking number
    booking_number = extract_booking_number(booking_id)
    
    # Build timeline from status history (if available) or current status
    timeline = []
    created_at = booking.get("created_at", "")
    
    # Always add booking created event
    timeline.append({
        "status": "Booking Created",
        "date": created_at.split(" ")[0] if created_at else "N/A",
        "time": created_at.split(" ")[1] if created_at and " " in created_at else "",
        "note": "Booking Created"
    })
    
    # Add other status changes based on current status
    if status_key in ["ACCEPTED", "TECH_ASSIGNED", "TECH_VISITED", "READY_FOR_PICKUP", "COMPLETED"]:
        timeline.append({
            "status": "Booking Accepted",
            "date": "Apr 02, 2026",
            "time": "12:09 PM",
            "note": "Booking Accepted"
        })
    
    if status_key in ["TECH_ASSIGNED", "TECH_VISITED", "READY_FOR_PICKUP", "COMPLETED"]:
        timeline.append({
            "status": "Technician Assigned",
            "date": "Apr 02, 2026",
            "time": "12:15 PM",
            "note": f"Technician {tech_name} assigned"
        })
    
    # Get current user info
    current_user = get_current_user(request)
    user_info = users.get(current_user, {})

    # Get vendor info for service center - look for vendor by city or default to first vendor
    vendor = None
    for username, user_data in users.items():
        if isinstance(user_data, dict) and user_data.get("role", "").lower() == "vendor":
            if user_data.get("city", "").lower() == booking.get("city", "").lower():
                vendor = user_data
                vendor["name"] = username
                break
    # If no city match, use any vendor
    if not vendor:
        for username, user_data in users.items():
            if isinstance(user_data, dict) and user_data.get("role", "").lower() == "vendor":
                vendor = user_data
                vendor["name"] = username
                break
    # Default vendor data if none found
    if not vendor:
        vendor = {
            "name": "InnoVibe Care.EV Mobility",
            "business_name": "InnoVibe Care.EV Mobility",
            "address": "Araku - Visakhapatnam Rd, Buchirajupalem, NSTL, Visakhapatnam, Andhra Pradesh, India",
            "phone": "9014336878",
            "email": "contact@innovibemobily.com",
            "city": booking.get("city", "Visakhapatnam")
        }

    # Calculate payment amounts if not present
    base_amount = float(booking.get("amount", 249.00))
    tax_amount = float(booking.get("tax", 0.00))
    total_amount = float(booking.get("total", base_amount))

    # Format booking date properly - use customer-filled service_date and timeslot from WhatsApp flow
    formatted_booking_date = booking.get("service_date", created_at.split(" ")[0] if created_at else "N/A")
    formatted_booking_time = booking.get("timeslot", booking.get("slot", created_at.split(" ")[1] if created_at and " " in created_at else ""))

    return templates.TemplateResponse("booking_detail_admin.html", {
        "request": request,
        "user": {
            "name": user_info.get("name", current_user),
            "email": user_info.get("email", f"{current_user}@innovibe.com"),
            "role": "Super Admin"
        },
        "vendor": vendor,
        "booking": {
            "id": booking_id,
            "number": booking_number,
            "display_id": f"BK{booking_number}",
            "user_name": user_name,
            "phone": phone[-10:] if len(phone) > 10 else phone,
            "full_phone": phone,
            "status": display_status,
            "status_key": status_key,
            "status_color": status_color,
            "service_type": booking.get("service_type", "Battery Diagnostics"),
            "issue": booking.get("issue", booking.get("service_type", "General Service")),
            "vehicle": booking.get("vehicle", "Ola S1"),
            "vehicle_model": booking.get("vehicle_model", ""),
            "registration": booking.get("registration", "N/A"),
            "make_year": booking.get("make_year", "2025"),
            "city": booking.get("city", ""),
            "slot": booking.get("slot", ""),
            "booking_date": formatted_booking_date,
            "booking_time": formatted_booking_time,
            "created_at": created_at,
            "payment_status": booking.get("payment_status", "success"),
            "amount": f"{base_amount:.2f}",
            "tax": f"{tax_amount:.2f}",
            "total": f"{total_amount:.2f}",
            "technician": tech_info or {"name": tech_name, "phone": tech_phone, "role": "Service Professional"},
            "technician_name": tech_name,
            "technician_phone": tech_phone,
            "timeline": timeline,
            "is_whatsapp": phone.startswith("91") or len(phone) > 10
        }
    })
