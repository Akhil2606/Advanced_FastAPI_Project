from datetime import datetime

from sqlalchemy import Column, DateTime, Integer, String

from app.db.base import Base


class CustomerHistory(Base):
    __tablename__ = "customer_history"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    customer_id = Column(
        Integer,
        nullable=False,
        index=True
    )

    version = Column(
        Integer,
        nullable=False
    )

    name = Column(
        String(150),
        nullable=False
    )

    email = Column(
        String(150),
        nullable=False
    )

    phone = Column(
        String(30),
        nullable=False
    )

    age = Column(
        Integer,
        nullable=False
    )

    city = Column(
        String(100),
        nullable=False
    )

    company_id = Column(
        Integer,
        nullable=False,
        index=True
    )

    created_at = Column(
        DateTime,
        default=datetime.utcnow,
        nullable=False
    )