import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Float, Boolean, DateTime, ForeignKey, Enum, Text
from sqlalchemy.dialects.postgresql import JSON
from sqlalchemy.orm import relationship
from core.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class Order(Base):
    __tablename__ = "orders"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    buyer_id = Column(String(36), ForeignKey("users.id"), nullable=False, index=True)
    site_id = Column(String(36), ForeignKey("construction_sites.id"), nullable=True)

    status = Column(
        Enum("pending","confirmed","packed","assigned","in_transit","delivered","cancelled", name="order_status"),
        default="pending",
    )

    subtotal = Column(Float, default=0.0)
    delivery_cost = Column(Float, default=0.0)
    gst_amount = Column(Float, default=0.0)
    total = Column(Float, default=0.0)
    savings = Column(Float, default=0.0)

    payment_status = Column(String(20), default="pending")
    payment_id = Column(String(100))
    razorpay_order_id = Column(String(100))

    delivery_instructions = Column(Text)
    status_timestamps = Column(JSON, default=dict)

    created_at = Column(DateTime(timezone=True), default=utcnow, index=True)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    buyer    = relationship("User",             back_populates="orders")
    site     = relationship("ConstructionSite", back_populates="orders")
    items    = relationship("OrderItem",        back_populates="order", cascade="all, delete-orphan")
    delivery = relationship("Delivery",         back_populates="order", uselist=False)
