import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Integer, Float, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from core.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class Category(Base):
    __tablename__ = "categories"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(80),  nullable=False)
    slug = Column(String(80),  unique=True, nullable=False)
    icon = Column(String(10))
    sort_order = Column(Integer, default=0)

    listings = relationship("Listing", back_populates="category", lazy="select")
