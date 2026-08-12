from datetime import datetime

from sqlalchemy import Column, DateTime, Integer, String

from app.db.base import Base


class ApprovalRequest(Base):
    __tablename__ = "approval_requests"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    entity = Column(
        String(100),
        nullable=False
    )

    entity_id = Column(
        Integer,
        nullable=False,
        index=True
    )

    company_id = Column(
        Integer,
        nullable=False,
        index=True
    )

    requested_by = Column(
        String(150),
        nullable=False
    )

    required_level = Column(
        Integer,
        nullable=False
    )

    current_level = Column(
        Integer,
        nullable=False,
        default=0
    )

    status = Column(
        String(30),
        nullable=False,
        default="PENDING"
    )

    created_at = Column(
        DateTime,
        default=datetime.utcnow,
        nullable=False
    )

    updated_at = Column(
        DateTime,
        default=datetime.utcnow,
        onupdate=datetime.utcnow,
        nullable=False
    )