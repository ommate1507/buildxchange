import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Float, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from core.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class ConstructionSite(Base):
    __tablename__ = "construction_sites"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    owner_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    name = Column(String(200), nullable=False)
    address = Column(String(500), nullable=False)
    city = Column(String(100))
    state = Column(String(100))
    pincode = Column(String(10))
    type = Column(String(30), default="residential")

    lat = Column(Float)
    lng = Column(Float)

    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=utcnow)

    owner  = relationship("User",  back_populates="sites")
    orders = relationship("Order", back_populates="site")
