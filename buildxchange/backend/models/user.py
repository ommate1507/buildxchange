import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Boolean, Float, Integer, DateTime, Enum
from sqlalchemy.orm import relationship
from core.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(120), nullable=False)
    email = Column(String(200), unique=True, nullable=False, index=True)
    phone = Column(String(20), unique=True, nullable=True)
    password_hash = Column(String(255), nullable=True)
    role = Column(
        Enum("buyer", "seller", "surplus_seller", "transporter", "admin", name="user_role"),
        nullable=False,
    )

    # Business / site info
    enterprise_name = Column(String(200))
    enterprise_address = Column(String(500))
    gst_number = Column(String(20))
    site_name = Column(String(200))
    site_address = Column(String(500))

    # Transporter fields
    vehicle_type = Column(String(50))
    vehicle_number = Column(String(30))
    capacity_kg = Column(Float)
    operating_area = Column(String(200))

    # Location
    lat = Column(Float)
    lng = Column(Float)

    # Status
    is_verified = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)

    # Ratings
    avg_rating = Column(Float, default=0.0)
    total_reviews = Column(Integer, default=0)

    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    # Relationships
    listings  = relationship("Listing",          back_populates="seller",      lazy="select")
    orders    = relationship("Order",            back_populates="buyer",       lazy="select")
    sites     = relationship("ConstructionSite", back_populates="owner",       lazy="select")
    deliveries = relationship("Delivery",        back_populates="transporter", lazy="select")
