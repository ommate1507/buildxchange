"""
schemas/auth.py
Pydantic models for authentication endpoints.

FIX: RegisterRequest now accepts EVERY field the frontend sends,
     including construction_type, material_types, completion_stage.
     Missing fields caused silent 422 Unprocessable Entity → user never saved.
"""
from pydantic import BaseModel, EmailStr, field_validator
from typing import Optional, List
from datetime import datetime


class RegisterRequest(BaseModel):
    # ── Step 1: basic info ────────────────────────────────────
    role:     str
    name:     str
    email:    EmailStr
    phone:    Optional[str] = None
    password: str

    # ── OTP verification ──────────────────────────────────────
    email_verified: Optional[bool] = False
    verify_token:   Optional[str]  = None

    # ── Location (from Google Maps or manual input) ───────────
    lat:     Optional[float] = None
    lng:     Optional[float] = None
    city:    Optional[str]   = None
    state:   Optional[str]   = None
    pincode: Optional[str]   = None
    address: Optional[str]   = None   # manual text fallback

    # ── Buyer fields ──────────────────────────────────────────
    site_name:         Optional[str] = None
    site_address:      Optional[str] = None
    construction_type: Optional[str] = None  # was MISSING — caused 422

    # ── Seller fields ─────────────────────────────────────────
    enterprise_name:    Optional[str]       = None
    enterprise_address: Optional[str]       = None
    gst_number:         Optional[str]       = None
    material_types:     Optional[List[str]] = None  # was MISSING

    # ── Surplus seller ────────────────────────────────────────
    completion_stage: Optional[str] = None  # was MISSING

    # ── Transporter ───────────────────────────────────────────
    vehicle_type:   Optional[str]   = None
    vehicle_number: Optional[str]   = None
    capacity_kg:    Optional[float] = None
    operating_area: Optional[str]   = None

    @field_validator("role")
    @classmethod
    def validate_role(cls, v):
        allowed = {"buyer", "seller", "surplus_seller", "transporter", "admin"}
        if v not in allowed:
            raise ValueError(f"role must be one of: {', '.join(sorted(allowed))}")
        return v

    @field_validator("password")
    @classmethod
    def validate_password(cls, v):
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters")
        return v

    # Allow any extra field the frontend accidentally sends — don't reject
    model_config = {"extra": "ignore"}


class LoginRequest(BaseModel):
    email:    EmailStr
    password: str


class EmailOTPSendRequest(BaseModel):
    email: EmailStr


class EmailOTPVerifyRequest(BaseModel):
    email: EmailStr
    otp:   str


class TokenResponse(BaseModel):
    access_token: str
    token_type:   str = "bearer"
    user:         dict


class UpdateProfileRequest(BaseModel):
    name:               Optional[str]   = None
    phone:              Optional[str]   = None
    enterprise_name:    Optional[str]   = None
    enterprise_address: Optional[str]   = None
    gst_number:         Optional[str]   = None
    lat:                Optional[float] = None
    lng:                Optional[float] = None

    model_config = {"extra": "ignore"}


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password:     str

    @field_validator("new_password")
    @classmethod
    def validate_new(cls, v):
        if len(v) < 8:
            raise ValueError("New password must be at least 8 characters")
        return v


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    email:    EmailStr
    otp:      str
    password: str

    @field_validator("password")
    @classmethod
    def validate_pwd(cls, v):
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters")
        return v
