from datetime import datetime

from fastapi import APIRouter, Depends

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.audit import create_audit_log

from app.core.dependencies import (
    get_current_company,
    get_current_user,
    get_database
)

from app.models.booking import Booking


router = APIRouter()


@router.post("/bookings")
def create_booking(
    resource_id: int,
    booking_time: datetime,
    db: Session = Depends(get_database),
    current_user: dict = Depends(get_current_user),
    company_id: int = Depends(get_current_company)
):
    existing_booking = (
        db.query(Booking)
        .filter(
            Booking.resource_id == resource_id,
            Booking.booking_time == booking_time,
            Booking.company_id == company_id,
            Booking.status == "CONFIRMED"
        )
        .first()
    )

    if existing_booking:
        return {
            "message": "Resource is already booked",
            "booking_id": existing_booking.id,
            "resource_id": resource_id,
            "booking_time": booking_time,
            "status": "ALREADY_BOOKED"
        }

    booking = Booking(
        resource_id=resource_id,
        user_email=current_user["email"],
        company_id=company_id,
        booking_time=booking_time,
        status="CONFIRMED"
    )

    try:
        db.add(booking)
        db.commit()
        db.refresh(booking)

    except IntegrityError:
        db.rollback()

        return {
            "message": "Resource is already booked",
            "resource_id": resource_id,
            "booking_time": booking_time,
            "status": "ALREADY_BOOKED"
        }

    create_audit_log(
        db=db,
        user_email=current_user["email"],
        action="CREATE",
        entity="BOOKING",
        entity_id=str(booking.id),
        company_id=company_id
    )

    return {
        "message": "Booking created successfully",
        "booking": {
            "id": booking.id,
            "resource_id": booking.resource_id,
            "user_email": booking.user_email,
            "company_id": booking.company_id,
            "booking_time": booking.booking_time,
            "status": booking.status
        }
    }


@router.get("/bookings")
def get_bookings(
    db: Session = Depends(get_database),
    current_user: dict = Depends(get_current_user),
    company_id: int = Depends(get_current_company)
):
    bookings = (
        db.query(Booking)
        .filter(
            Booking.company_id == company_id
        )
        .order_by(
            Booking.booking_time.asc()
        )
        .all()
    )

    return {
        "company_id": company_id,
        "count": len(bookings),
        "bookings": [
            {
                "id": booking.id,
                "resource_id": booking.resource_id,
                "user_email": booking.user_email,
                "booking_time": booking.booking_time,
                "status": booking.status
            }
            for booking in bookings
        ]
    }