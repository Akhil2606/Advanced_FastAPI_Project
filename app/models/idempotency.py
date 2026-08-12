from datetime import datetime

from sqlalchemy import Column, DateTime, Integer, String, Text, UniqueConstraint

from app.db.base import Base


class IdempotencyRecord(Base):
    __tablename__ = "idempotency_records"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    idempotency_key = Column(
        String(255),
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

    response = Column(
        Text,
        nullable=False
    )

    created_at = Column(
        DateTime,
        default=datetime.utcnow,
        nullable=False
    )

    __table_args__ = (
        UniqueConstraint(
            "idempotency_key",
            "company_id",
            name="uq_idempotency_key_company"
        ),
    )