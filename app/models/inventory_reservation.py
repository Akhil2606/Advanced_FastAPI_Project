from datetime import datetime

from sqlalchemy import Column, DateTime, Integer, String

from app.db.base import Base


class InventoryReservation(Base):
    __tablename__ = "inventory_reservations"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    product_id = Column(
        Integer,
        nullable=False,
        index=True
    )

    company_id = Column(
        Integer,
        nullable=False,
        index=True
    )

    user_email = Column(
        String(150),
        nullable=False
    )

    quantity = Column(
        Integer,
        nullable=False
    )

    status = Column(
        String(30),
        nullable=False,
        default="ACTIVE"
    )

    expires_at = Column(
        DateTime,
        nullable=False
    )

    created_at = Column(
        DateTime,
        default=datetime.utcnow,
        nullable=False
    )