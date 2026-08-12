from datetime import datetime, timedelta

from fastapi import APIRouter, Depends

from sqlalchemy.orm import Session

from app.core.audit import create_audit_log

from app.core.dependencies import (
    get_current_company,
    get_current_user,
    get_database
)

from app.models.inventory import Inventory
from app.models.inventory_reservation import InventoryReservation


router = APIRouter()


def release_expired_reservations(
    db: Session,
    company_id: int
):
    now = datetime.utcnow()

    expired_reservations = (
        db.query(InventoryReservation)
        .filter(
            InventoryReservation.company_id == company_id,
            InventoryReservation.status == "ACTIVE",
            InventoryReservation.expires_at <= now
        )
        .all()
    )

    for reservation in expired_reservations:
        inventory = (
            db.query(Inventory)
            .filter(
                Inventory.product_id == reservation.product_id,
                Inventory.company_id == company_id
            )
            .first()
        )

        if inventory:
            inventory.reserved_stock = max(
                0,
                inventory.reserved_stock - reservation.quantity
            )

        reservation.status = "EXPIRED"

    if expired_reservations:
        db.commit()

    return len(expired_reservations)


@router.post("/inventory")
def create_inventory(
    product_id: int,
    total_stock: int,
    db: Session = Depends(get_database),
    current_user: dict = Depends(get_current_user),
    company_id: int = Depends(get_current_company)
):
    if total_stock < 0:
        return {
            "error": "total_stock cannot be negative"
        }

    existing_inventory = (
        db.query(Inventory)
        .filter(
            Inventory.product_id == product_id,
            Inventory.company_id == company_id
        )
        .first()
    )

    if existing_inventory:
        return {
            "error": "Inventory already exists for this product"
        }

    inventory = Inventory(
        product_id=product_id,
        company_id=company_id,
        total_stock=total_stock,
        reserved_stock=0
    )

    db.add(inventory)
    db.commit()
    db.refresh(inventory)

    create_audit_log(
        db=db,
        user_email=current_user["email"],
        action="CREATE",
        entity="INVENTORY",
        entity_id=str(inventory.id),
        company_id=company_id
    )

    return {
        "message": "Inventory created successfully",
        "inventory": {
            "id": inventory.id,
            "product_id": inventory.product_id,
            "company_id": inventory.company_id,
            "total_stock": inventory.total_stock,
            "reserved_stock": inventory.reserved_stock,
            "available_stock": (
                inventory.total_stock
                - inventory.reserved_stock
            )
        }
    }


@router.post("/inventory/{product_id}/reserve")
def reserve_inventory(
    product_id: int,
    quantity: int,
    duration_minutes: int = 10,
    db: Session = Depends(get_database),
    current_user: dict = Depends(get_current_user),
    company_id: int = Depends(get_current_company)
):
    if quantity <= 0:
        return {
            "error": "quantity must be greater than 0"
        }

    if duration_minutes <= 0:
        return {
            "error": "duration_minutes must be greater than 0"
        }

    release_expired_reservations(
        db=db,
        company_id=company_id
    )

    inventory = (
        db.query(Inventory)
        .filter(
            Inventory.product_id == product_id,
            Inventory.company_id == company_id
        )
        .first()
    )

    if not inventory:
        return {
            "error": "Inventory not found"
        }

    available_stock = (
        inventory.total_stock
        - inventory.reserved_stock
    )

    if quantity > available_stock:
        return {
            "error": "Insufficient available stock",
            "available_stock": available_stock,
            "requested_quantity": quantity
        }

    inventory.reserved_stock += quantity

    reservation = InventoryReservation(
        product_id=product_id,
        company_id=company_id,
        user_email=current_user["email"],
        quantity=quantity,
        status="ACTIVE",
        expires_at=(
            datetime.utcnow()
            + timedelta(minutes=duration_minutes)
        )
    )

    db.add(reservation)
    db.commit()
    db.refresh(reservation)

    create_audit_log(
        db=db,
        user_email=current_user["email"],
        action="CREATE",
        entity="INVENTORY_RESERVATION",
        entity_id=str(reservation.id),
        company_id=company_id
    )

    return {
        "message": "Inventory reserved successfully",
        "reservation": {
            "id": reservation.id,
            "product_id": reservation.product_id,
            "quantity": reservation.quantity,
            "status": reservation.status,
            "expires_at": reservation.expires_at
        },
        "inventory": {
            "total_stock": inventory.total_stock,
            "reserved_stock": inventory.reserved_stock,
            "available_stock": (
                inventory.total_stock
                - inventory.reserved_stock
            )
        }
    }


@router.post("/inventory/reservations/{reservation_id}/release")
def release_reservation(
    reservation_id: int,
    db: Session = Depends(get_database),
    current_user: dict = Depends(get_current_user),
    company_id: int = Depends(get_current_company)
):
    reservation = (
        db.query(InventoryReservation)
        .filter(
            InventoryReservation.id == reservation_id,
            InventoryReservation.company_id == company_id
        )
        .first()
    )

    if not reservation:
        return {
            "error": "Reservation not found"
        }

    if reservation.status != "ACTIVE":
        return {
            "error": (
                f"Reservation is already "
                f"{reservation.status}"
            )
        }

    inventory = (
        db.query(Inventory)
        .filter(
            Inventory.product_id == reservation.product_id,
            Inventory.company_id == company_id
        )
        .first()
    )

    if inventory:
        inventory.reserved_stock = max(
            0,
            inventory.reserved_stock - reservation.quantity
        )

    reservation.status = "RELEASED"

    db.commit()

    create_audit_log(
        db=db,
        user_email=current_user["email"],
        action="UPDATE",
        entity="INVENTORY_RESERVATION",
        entity_id=str(reservation.id),
        company_id=company_id
    )

    return {
        "message": "Reservation released successfully",
        "reservation_id": reservation.id,
        "status": reservation.status
    }


@router.get("/inventory")
def get_inventory(
    db: Session = Depends(get_database),
    current_user: dict = Depends(get_current_user),
    company_id: int = Depends(get_current_company)
):
    release_expired_reservations(
        db=db,
        company_id=company_id
    )

    inventory_items = (
        db.query(Inventory)
        .filter(
            Inventory.company_id == company_id
        )
        .order_by(
            Inventory.product_id.asc()
        )
        .all()
    )

    return {
        "company_id": company_id,
        "count": len(inventory_items),
        "inventory": [
            {
                "id": item.id,
                "product_id": item.product_id,
                "total_stock": item.total_stock,
                "reserved_stock": item.reserved_stock,
                "available_stock": (
                    item.total_stock
                    - item.reserved_stock
                )
            }
            for item in inventory_items
        ]
    }


@router.get("/inventory/reservations")
def get_reservations(
    db: Session = Depends(get_database),
    current_user: dict = Depends(get_current_user),
    company_id: int = Depends(get_current_company)
):
    release_expired_reservations(
        db=db,
        company_id=company_id
    )

    reservations = (
        db.query(InventoryReservation)
        .filter(
            InventoryReservation.company_id == company_id
        )
        .order_by(
            InventoryReservation.created_at.desc()
        )
        .all()
    )

    return {
        "company_id": company_id,
        "count": len(reservations),
        "reservations": [
            {
                "id": reservation.id,
                "product_id": reservation.product_id,
                "user_email": reservation.user_email,
                "quantity": reservation.quantity,
                "status": reservation.status,
                "expires_at": reservation.expires_at,
                "created_at": reservation.created_at
            }
            for reservation in reservations
        ]
    }