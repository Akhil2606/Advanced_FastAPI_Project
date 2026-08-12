from datetime import datetime

from sqlalchemy import (
    Column,
    DateTime,
    Integer,
    String,
    UniqueConstraint
)

from app.db.base import Base


class Booking(Base):
    __tablename__ = "bookings"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    resource_id = Column(
        Integer,
        nullable=False,
        index=True
    )

    user_email = Column(
        String(150),
        nullable=False
    )

    company_id = Column(
        Integer,
        nullable=False,
        index=True
    )

    booking_time = Column(
        DateTime,
        nullable=False
    )

    status = Column(
        String(30),
        nullable=False,
        default="CONFIRMED"
    )

    created_at = Column(
        DateTime,
        default=datetime.utcnow,
        nullable=False
    )

    __table_args__ = (
        UniqueConstraint(
            "resource_id",
            "booking_time",
            "company_id",
            name="uq_resource_booking_time_company"
        ),
    )