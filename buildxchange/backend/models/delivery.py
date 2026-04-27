import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Float, DateTime, ForeignKey, Enum
from sqlalchemy.orm import relationship
from core.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class Delivery(Base):
    __tablename__ = "deliveries"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    order_id = Column(String(36), ForeignKey("orders.id"), nullable=False, unique=True)
    transporter_id = Column(String(36), ForeignKey("users.id"), nullable=True)

    pickup_address = Column(String(500), nullable=False)
    drop_address = Column(String(500), nullable=False)
    pickup_lat = Column(Float)
    pickup_lng = Column(Float)
    drop_lat = Column(Float)
    drop_lng = Column(Float)

    distance_km = Column(Float)
    weight_kg = Column(Float)
    charge = Column(Float, default=0.0)

    status = Column(
        Enum("pending","assigned","in_transit","delivered", name="delivery_status"),
        default="pending",
    )

    estimated_delivery = Column(DateTime(timezone=True))
    completed_at = Column(DateTime(timezone=True))
    assigned_at = Column(DateTime(timezone=True))

    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    order       = relationship("Order", back_populates="delivery")
    transporter = relationship("User",  back_populates="deliveries")

    order       = relationship("Order", back_populates="delivery")
    transporter = relationship("User",  back_populates="deliveries")
