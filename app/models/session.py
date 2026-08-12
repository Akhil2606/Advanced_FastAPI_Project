from datetime import datetime

from sqlalchemy import Column, DateTime, Integer, String

from app.db.base import Base


class UserSession(Base):
    __tablename__ = "user_sessions"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(150), nullable=False, index=True)
    session_token = Column(
        String(255),
        nullable=False,
        unique=True,
        index=True
    )
    created_at = Column(
        DateTime,
        default=datetime.utcnow,
        nullable=False
    )
    last_active_at = Column(
        DateTime,
        default=datetime.utcnow,
        nullable=False
    )
    is_active = Column(
        Integer,
        default=1,
        nullable=False
    )