import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Boolean, DateTime
from core.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class OTPCode(Base):
    __tablename__ = "otp_codes"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    identifier = Column(String(200), nullable=False, index=True)  # email or phone
    code = Column(String(10),  nullable=False)
    used = Column(Boolean, default=False)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow)
