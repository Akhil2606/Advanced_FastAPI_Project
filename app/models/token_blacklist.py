from datetime import datetime

from sqlalchemy import Column, DateTime, Integer, String

from app.db.base import Base


class TokenBlacklist(Base):
    __tablename__ = "token_blacklist"

    id = Column(Integer, primary_key=True, index=True)
    token = Column(String(500), nullable=False, unique=True, index=True)
    blacklisted_at = Column(
        DateTime,
        default=datetime.utcnow,
        nullable=False
    )