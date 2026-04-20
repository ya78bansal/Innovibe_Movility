from fastapi import APIRouter, Request, Body
from fastapi.templating import Jinja2Templates
from services.booking_service import load_bookings, update_booking_status
from services.technician_service import assign_technician

router = APIRouter()
templates = Jinja2Templates(directory="templates")


@router.get("/api/bookings")
def get_bookings():
    return load_bookings()


@router.get("/bookings")
def bookings_page(request: Request):
    return templates.TemplateResponse("bookings.html", {"request": request})


@router.post("/api/bookings/update-status")
def update_status(payload: dict = Body(...)):
    booking_id = payload.get("booking_id")
    status = payload.get("status")

    return update_booking_status(booking_id, status)

@router.get("/api/test-accept")
def test_accept():
    return update_booking_status("INV-BK-0004", "ACCEPTED")

@router.get("/api/bookings/assign-tech/{booking_id}")
def assign_tech(booking_id: str):
    return assign_technician(booking_id)