from pydantic import BaseModel
from typing import Optional


# ── Cashfree schemas ──
class CashfreeCreateRequest(BaseModel):
    order_id: str


class CashfreeCreateResponse(BaseModel):
    cf_order_id:        str
    payment_session_id: Optional[str] = None
    order_amount:       float
    order_currency:     str = "INR"
    dev_mode:           bool = False


class CashfreeVerifyRequest(BaseModel):
    order_id:    str
    cf_order_id: str


class CashfreeVerifyResponse(BaseModel):
    success: bool
    message: str
    status:  Optional[str] = None


# ── Legacy Razorpay schemas (kept for backwards compat) ──
class RazorpayOrderRequest(BaseModel):
    order_id: str


class RazorpayOrderResponse(BaseModel):
    razorpay_order_id: str
    amount:            int     # in paise
    currency:          str
    key_id:            str


class PaymentVerifyRequest(BaseModel):
    order_id:            str
    razorpay_order_id:   str
    razorpay_payment_id: str
    razorpay_signature:  str


class PaymentVerifyResponse(BaseModel):
    success: bool
    message: str
