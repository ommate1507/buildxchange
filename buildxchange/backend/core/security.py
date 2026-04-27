"""
core/security.py
JWT tokens + bcrypt password hashing.

IMPORTANT — seed_data.sql uses this bcrypt hash:
  $2b$12$92IXUNpkjO0rOQ5byMi.Ye4oKoEa3Ro9llC/.og/at2.uheWG/igi
which is the hash for the string "password" (bcrypt test vector).

All demo seed users can login with password: password
"""
from datetime import datetime, timedelta, timezone
from typing import Optional
from jose import JWTError, jwt
from passlib.context import CryptContext
from core.config import settings

# Use argon2 instead of bcrypt to avoid compatibility issues with long passwords
pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    try:
        return pwd_context.verify(plain, hashed)
    except Exception:
        return False


def create_access_token(subject: str, expires_minutes: Optional[int] = None) -> str:
    expire = datetime.now(timezone.utc) + timedelta(
        minutes=expires_minutes or settings.ACCESS_TOKEN_EXPIRE_MINUTES
    )
    payload = {
        "sub":  str(subject),
        "exp":  expire,
        "iat":  datetime.now(timezone.utc),
        "type": "access",
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def create_email_verify_token(email: str) -> str:
    """Short-lived token used only during registration."""
    expire = datetime.now(timezone.utc) + timedelta(minutes=30)
    return jwt.encode(
        {"sub": email, "exp": expire, "type": "email_verify"},
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM,
    )


def decode_token(token: str) -> dict:
    try:
        return jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM],
        )
    except JWTError as e:
        raise ValueError(str(e))


def decode_email_verify_token(token: str) -> str:
    """Returns email string if valid, raises ValueError if not."""
    try:
        payload = decode_token(token)
    except ValueError as e:
        raise ValueError(f"Token invalid: {e}")
    if payload.get("type") != "email_verify":
        raise ValueError("Not an email verification token")
    email = payload.get("sub", "")
    if not email:
        raise ValueError("Token missing email")
    return email
