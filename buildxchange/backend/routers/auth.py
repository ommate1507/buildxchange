"""
routers/auth.py  — BuildXchange Authentication Router

BUGS FIXED:
  1. RegisterRequest now accepts construction_type, material_types, completion_stage
     (missing fields caused 422 error, user never saved to DB)
  2. db.flush() exceptions now caught + re-raised with clear message
  3. Added explicit try/except around db.commit() so any DB error surfaces
  4. verify_token expiry extended to 30 min
  5. Added /forgot-password and /reset-password endpoints
  6. Session token: 7 days (was 15 min)
"""
from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete

from core.config       import settings
from core.database     import get_db
from core.security     import (hash_password, verify_password,
                                create_access_token, create_email_verify_token,
                                decode_email_verify_token)
from core.dependencies import get_current_user
from models.user       import User
from models.otp        import OTPCode
from models.site       import ConstructionSite
from schemas.auth      import (RegisterRequest, UpdateProfileRequest,
                                ChangePasswordRequest, EmailOTPSendRequest,
                                EmailOTPVerifyRequest, ForgotPasswordRequest,
                                ResetPasswordRequest)
from services.email_service import send_email_otp

router = APIRouter()


def _user_dict(user: User) -> dict:
    """Serialize User ORM object to dict the frontend expects."""
    return {
        "id":               user.id,
        "name":             user.name             or "",
        "email":            user.email            or "",
        "phone":            user.phone            or "",
        "role":             user.role,
        "is_verified":      bool(user.is_verified),
        "enterprise_name":  user.enterprise_name  or "",
        "site_name":        user.site_name        or "",
        "vehicle_number":   user.vehicle_number   or "",
        "vehicle_type":     user.vehicle_type     or "",
        "operating_area":   user.operating_area   or "",
        "gst_number":       user.gst_number       or "",
        "lat":              user.lat,
        "lng":              user.lng,
        "avg_rating":       float(user.avg_rating or 0),
        "total_reviews":    int(user.total_reviews or 0),
        "created_at":       user.created_at.isoformat() if user.created_at else "",
    }


# ─────────────────────────────────────────────────────────────
# POST /api/auth/login
# ─────────────────────────────────────────────────────────────
@router.post("/login")
async def login(
    form: OAuth2PasswordRequestForm = Depends(),
    db:   AsyncSession              = Depends(get_db),
):
    email = (form.username or "").strip().lower()
    if not email:
        raise HTTPException(400, "Email is required")

    result = await db.execute(select(User).where(User.email == email))
    user   = result.scalar_one_or_none()

    if not user:
        raise HTTPException(401, "No account found with this email.")

    if not user.password_hash:
        raise HTTPException(401, "No password set for this account.")

    if not verify_password(form.password, user.password_hash):
        raise HTTPException(401, "Incorrect password.")

    if not user.is_active:
        raise HTTPException(403, "Account is deactivated.")

    token = create_access_token(user.id)
    return {"access_token": token, "token_type": "bearer", "user": _user_dict(user)}


# ─────────────────────────────────────────────────────────────
# POST /api/auth/register
# ─────────────────────────────────────────────────────────────
@router.post("/register", status_code=201)
async def register(
    payload: RegisterRequest,
    db: AsyncSession = Depends(get_db),
):
    print(f"[REGISTER] Starting registration for {payload.email}")
    
    # Test database connection
    try:
        test_result = await db.execute(select(User).limit(1))
        print(f"[REGISTER] DB connection test passed")
    except Exception as e:
        print(f"[REGISTER] DB connection test failed: {e}")
        raise HTTPException(500, "Database connection error")
    
    # 1. Validate OTP token
    if not payload.verify_token:
        raise HTTPException(400, "email_verified token required. Complete OTP verification first.")

    try:
        verified_email = decode_email_verify_token(payload.verify_token)
    except ValueError as e:
        raise HTTPException(400, f"Verification token invalid or expired: {e}. Please request a new OTP.")

    if verified_email.lower() != payload.email.lower():
        raise HTTPException(400, "Verification token does not match the email address.")

    # 2. Check duplicate
    dup = await db.execute(select(User).where(User.email == payload.email.lower()))
    if dup.scalar_one_or_none():
        raise HTTPException(409, "An account with this email already exists. Please login.")

    # Also check duplicate phone if provided
    if payload.phone:
        dup_phone = await db.execute(
            select(User).where(User.phone == payload.phone.strip())
        )
        if dup_phone.scalar_one_or_none():
            raise HTTPException(409, "An account with this phone number already exists.")

    # 3. Build User object
    print(f"[REGISTER] Creating user object for {payload.email}")
    user = User(
        name         = payload.name.strip(),
        email        = payload.email.lower().strip(),
        phone        = payload.phone.strip() if payload.phone else None,
        password_hash = hash_password(payload.password),
        role         = payload.role,
        is_verified  = True,
        is_active    = True,
    )
    print(f"[REGISTER] User object created: {user.name}, {user.email}, role: {user.role}")

    try:
        print(f"[REGISTER] Adding user to session")
        db.add(user)
        print(f"[REGISTER] User added, about to flush")
        await db.flush()   # sends INSERT to DB, gets user.id
        print(f"[REGISTER] Flush successful, user.id: {user.id}")
        
        # Try committing
        print(f"[REGISTER] About to commit")
        await db.commit()
        print(f"[REGISTER] Commit successful")
        await db.refresh(user)
        print(f"[REGISTER] Refresh successful")
        
    except Exception as e:
        await db.rollback()
        print(f"[REGISTER] DB error: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()
        raise HTTPException(500, f"Database error while creating account: {str(e)}")

    # 4. Auto-create construction site
    if payload.role in ("buyer", "surplus_seller"):
        site_name = payload.site_name or (payload.name + "'s Site")
        site_addr = payload.site_address or payload.address or ""
        if site_name:
            try:
                site = ConstructionSite(
                    owner_id = user.id,
                    name     = site_name,
                    address  = site_addr,
                    type     = payload.construction_type or "residential",
                    lat      = payload.lat,
                    lng      = payload.lng,
                )
                db.add(site)
                await db.flush()
                print(f"[REGISTER] Site created: {site.id} for user {user.id}")
            except Exception as e:
                print(f"[REGISTER] Site creation error (non-fatal): {e}")
                # Don't raise, site is optional

    # 5. COMMIT — this is what actually writes to PostgreSQL
    try:
        print(f"[REGISTER] About to commit user {user.id}")
        await db.commit()
        await db.refresh(user)
        print(f"[REGISTER] Commit successful for user {user.id}")
    except Exception as e:
        await db.rollback()
        print(f"[REGISTER] DB commit error: {type(e).__name__}: {e}")
        raise HTTPException(500, f"Failed to save account: {str(e)}")

    print(f"[REGISTER] New user created: {user.email} | role: {user.role} | id: {user.id}")

    # 6. Return token
    token = create_access_token(user.id)
    return {"access_token": token, "token_type": "bearer", "user": _user_dict(user)}


# ─────────────────────────────────────────────────────────────
# POST /api/auth/email-otp/send
# ─────────────────────────────────────────────────────────────
@router.post("/email-otp/send")
async def send_otp_email(
    payload: EmailOTPSendRequest,
    db:      AsyncSession = Depends(get_db),
):
    try:
        email = payload.email.lower().strip()

        # Delete old OTPs for this email
        await db.execute(delete(OTPCode).where(OTPCode.identifier == email))
        await db.commit()

        otp, dev_mode = send_email_otp(email)
        expires_at = datetime.now(timezone.utc) + timedelta(minutes=10)

        db.add(OTPCode(identifier=email, code=otp, expires_at=expires_at, used=False))
        await db.commit()

        response_data = {"message": "Verification code sent", "expires_minutes": 10}
        if dev_mode:
            response_data["dev_otp"] = otp
        return response_data

    except HTTPException:
        raise
    except Exception as e:
        print(f"[OTP SEND ERROR] {type(e).__name__}: {e}")
        raise HTTPException(500, f"Failed to send OTP: {str(e)}")


# ─────────────────────────────────────────────────────────────
# POST /api/auth/email-otp/verify
# ─────────────────────────────────────────────────────────────
@router.post("/email-otp/verify")
async def verify_otp_email(
    payload: EmailOTPVerifyRequest,
    db:      AsyncSession = Depends(get_db),
):
    email = payload.email.lower().strip()
    otp   = payload.otp.strip()
    now   = datetime.now(timezone.utc)

    result = await db.execute(
        select(OTPCode).where(
            OTPCode.identifier == email,
            OTPCode.code       == otp,
            OTPCode.used       == False,
            OTPCode.expires_at >  now,
        )
    )
    record = result.scalar_one_or_none()

    if not record:
        raise HTTPException(400, "Invalid or expired verification code. Request a new one.")

    record.used = True
    await db.commit()

    # Return a 30-minute signed token proving this email was verified
    token = create_email_verify_token(email)
    return {"message": "Email verified successfully", "token": token}


# ─────────────────────────────────────────────────────────────
# POST /api/auth/forgot-password
# ─────────────────────────────────────────────────────────────
@router.post("/forgot-password")
async def forgot_password(
    payload: ForgotPasswordRequest,
    db:      AsyncSession = Depends(get_db),
):
    """Send OTP to email for password reset."""
    email = payload.email.lower().strip()

    result = await db.execute(select(User).where(User.email == email))
    user   = result.scalar_one_or_none()

    # Always return success to prevent email enumeration
    if not user:
        return {"message": "If this email exists, a reset code has been sent."}

    try:
        await db.execute(delete(OTPCode).where(OTPCode.identifier == f"reset:{email}"))
        await db.commit()

        otp, dev_mode = send_email_otp(email)
        expires_at = datetime.now(timezone.utc) + timedelta(minutes=15)

        db.add(OTPCode(identifier=f"reset:{email}", code=otp, expires_at=expires_at, used=False))
        await db.commit()

        response_data = {"message": "Password reset code sent to your email."}
        if dev_mode:
            response_data["dev_otp"] = otp
        return response_data

    except Exception as e:
        print(f"[FORGOT PWD ERROR] {e}")
        raise HTTPException(500, "Failed to send reset code.")


# ─────────────────────────────────────────────────────────────
# POST /api/auth/reset-password
# ─────────────────────────────────────────────────────────────
@router.post("/reset-password")
async def reset_password(
    payload: ResetPasswordRequest,
    db:      AsyncSession = Depends(get_db),
):
    """Verify OTP and set new password."""
    email = payload.email.lower().strip()
    now   = datetime.now(timezone.utc)

    result = await db.execute(
        select(OTPCode).where(
            OTPCode.identifier == f"reset:{email}",
            OTPCode.code       == payload.otp.strip(),
            OTPCode.used       == False,
            OTPCode.expires_at >  now,
        )
    )
    record = result.scalar_one_or_none()

    if not record:
        raise HTTPException(400, "Invalid or expired reset code. Request a new one.")

    user_result = await db.execute(select(User).where(User.email == email))
    user        = user_result.scalar_one_or_none()

    if not user:
        raise HTTPException(404, "Account not found.")

    record.used           = True
    user.password_hash    = hash_password(payload.password)

    await db.commit()
    return {"message": "Password reset successfully. You can now login."}


# ─────────────────────────────────────────────────────────────
# GET /api/auth/me
# ─────────────────────────────────────────────────────────────
@router.get("/me")
def get_me(current_user: User = Depends(get_current_user)):
    return _user_dict(current_user)


# ─────────────────────────────────────────────────────────────
# PUT /api/auth/me
# ─────────────────────────────────────────────────────────────
@router.put("/me")
async def update_me(
    payload:      UpdateProfileRequest,
    current_user: User         = Depends(get_current_user),
    db:           AsyncSession = Depends(get_db),
):
    for field, value in payload.model_dump(exclude_none=True).items():
        if hasattr(current_user, field):
            setattr(current_user, field, value)
    await db.commit()
    await db.refresh(current_user)
    return _user_dict(current_user)


# ─────────────────────────────────────────────────────────────
# POST /api/auth/change-password
# ─────────────────────────────────────────────────────────────
@router.post("/change-password")
async def change_password(
    payload:      ChangePasswordRequest,
    current_user: User         = Depends(get_current_user),
    db:           AsyncSession = Depends(get_db),
):
    if not verify_password(payload.current_password, current_user.password_hash or ""):
        raise HTTPException(400, "Current password is incorrect.")
    current_user.password_hash = hash_password(payload.new_password)
    await db.commit()
    return {"message": "Password updated successfully."}
