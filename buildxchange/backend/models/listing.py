import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Float, Boolean, Integer, DateTime, ForeignKey, Enum, Text
from sqlalchemy.orm import relationship
from core.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class Listing(Base):
    __tablename__ = "listings"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    seller_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    category_id = Column(String(36), ForeignKey("categories.id"), nullable=True)

    name = Column(String(200), nullable=False)
    description = Column(Text)
    brand = Column(String(100))

    condition = Column(Enum("new", "surplus", name="condition_type"), nullable=False)
    condition_detail = Column(String(30))

    price = Column(Float, nullable=False)
    market_price = Column(Float)
    unit = Column(String(20), nullable=False)
    quantity = Column(Float, nullable=False)
    gst_rate = Column(Float, default=18.0)

    # Stored as comma-separated string (SQLite/Postgres compatible)
    image_urls = Column(Text)

    lat = Column(Float)
    lng = Column(Float)

    is_active = Column(Boolean, default=True)
    total_sold = Column(Float, default=0.0)
    views = Column(Integer, default=0)
    enquiries = Column(Integer, default=0)

    created_at = Column(DateTime(timezone=True), default=utcnow)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    # Relationships
    seller   = relationship("User",     back_populates="listings")
    category = relationship("Category", back_populates="listings")
    order_items = relationship("OrderItem", back_populates="listing")

    @property
    def image_url_list(self) -> list:
        if not self.image_urls:
            return []
        return [u.strip() for u in self.image_urls.split(",") if u.strip()]
