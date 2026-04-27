"""
core/dependencies.py
FastAPI dependency injection for authentication.
"""
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from core.database import get_db
from core.security import decode_token
from models.user import User

# tokenUrl must match the actual login endpoint
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login", auto_error=True)


async def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db),
) -> User:
    """
    Validate JWT token and return the current user.
    Raises HTTP 401 if token is invalid/expired.
    Raises HTTP 401 if user not found or inactive.
    """
    err = HTTPException(
        status_code = status.HTTP_401_UNAUTHORIZED,
        detail      = "Session expired. Please login again.",
        headers     = {"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = decode_token(token)
        user_id = payload.get("sub")
        if not user_id:
            raise err
        if payload.get("type") not in ("access", None):
            raise err
    except ValueError:
        raise err

    result = await db.execute(select(User).where(User.id == user_id))
    user   = result.scalar_one_or_none()
    if not user:
        raise err
    if not user.is_active:
        raise HTTPException(403, "Account is deactivated. Contact support.")
    return user


def require_roles(*roles: str):
    """
    Dependency factory that enforces role-based access.
    Usage:  current_user = Depends(require_roles("seller", "admin"))
    """
    async def _check(
        current_user: User = Depends(get_current_user)
    ) -> User:
        if current_user.role not in roles and "admin" not in roles:
            raise HTTPException(
                status_code = 403,
                detail = f"Access denied. Required: {' or '.join(roles)}",
            )
        # Admin can access everything
        if current_user.role == "admin":
            return current_user
        if current_user.role not in roles:
            raise HTTPException(
                status_code = 403,
                detail = f"Access denied. Required: {' or '.join(roles)}",
            )
        return current_user
    return _check
