import uuid
from sqlalchemy import Column, String, Float, ForeignKey
from sqlalchemy.orm import relationship
from core.database import Base


class OrderItem(Base):
    __tablename__ = "order_items"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    order_id = Column(String(36), ForeignKey("orders.id",   ondelete="CASCADE"), nullable=False, index=True)
    listing_id = Column(String(36), ForeignKey("listings.id"), nullable=False)
    seller_id = Column(String(36), ForeignKey("users.id"), nullable=True)

    name = Column(String(200), nullable=False)
    quantity = Column(Float, nullable=False)
    unit_price = Column(Float, nullable=False)
    unit = Column(String(20), nullable=False)

    order   = relationship("Order",   back_populates="items")
    listing = relationship("Listing", back_populates="order_items")
