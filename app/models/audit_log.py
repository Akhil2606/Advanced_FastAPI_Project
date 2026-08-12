from datetime import datetime

from sqlalchemy import Column, DateTime, Integer, String

from app.db.base import Base


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)

    user_email = Column(
        String(150),
        nullable=False,
        index=True
    )

    company_id = Column(
        Integer,
        nullable=True,
        index=True
    )

    action = Column(
        String(50),
        nullable=False,
        index=True
    )

    entity = Column(
        String(100),
        nullable=False
    )

    entity_id = Column(
        String(100),
        nullable=True
    )

    created_at = Column(
        DateTime,
        default=datetime.utcnow,
        nullable=False
    )