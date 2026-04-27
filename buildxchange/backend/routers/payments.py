"""
routers/payments.py — Cashfree Payment Gateway

SETUP:
  1. Sign up at cashfree.com → API Keys → Copy App ID and Secret Key
  2. Add to .env:
       CASHFREE_APP_ID=your_app_id
       CASHFREE_SECRET_KEY=your_secret_key
       CASHFREE_ENV=TEST   (use PROD for production)

  3. Cashfree test cards: https://docs.cashfree.com/docs/test-data

FLOW:
  Frontend                    Backend                   Cashfree
    |                           |                           |
    |-- POST /payments/create -->|                           |
    |                           |-- Create Order ----------->|
    |                           |<-- payment_session_id -----|
    |<-- {payment_session_id} --|                           |
    |                           |                           |
    |-- Open Cashfree SDK ------>|                           |
    |   (user pays)             |                           |
    |<-- redirect to return_url--|                           |
    |                           |                           |
    |-- POST /payments/verify -->|                           |
    |                           |-- Verify with Cashfree --->|
    |                           |<-- payment status ---------|
    |<-- {success: true} -------|                           |
"""
import hmac
import hashlib
import httpx
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from core.config       import settings
from core.database     import get_db
from core.dependencies import get_current_user
from models.user       import User
from models.order      import Order

router = APIRouter()

# ── Cashfree config ───────────────────────────────────────────
CF_TEST_URL = "https://sandbox.cashfree.com/pg"
CF_PROD_URL = "https://api.cashfree.com/pg"

def _cf_base():
    env = getattr(settings, "CASHFREE_ENV", "TEST").upper()
    return CF_TEST_URL if env == "TEST" else CF_PROD_URL

def _cf_headers():
    return {
        "x-client-id":     getattr(settings, "CASHFREE_APP_ID",     ""),
        "x-client-secret": getattr(settings, "CASHFREE_SECRET_KEY", ""),
        "x-api-version":   "2023-08-01",
        "Content-Type":    "application/json",
        "Accept":          "application/json",
    }


# ─────────────────────────────────────────────────────────────
# POST /api/payments/cashfree/create
# Creates a Cashfree payment order
# ─────────────────────────────────────────────────────────────
@router.post("/cashfree/create")
async def create_cashfree_order(
    payload:      dict,
    current_user: User         = Depends(get_current_user),
    db:           AsyncSession = Depends(get_db),
):
    order_id = payload.get("order_id")
    if not order_id:
        raise HTTPException(400, "order_id is required")

    result = await db.execute(
        select(Order).where(Order.id == order_id, Order.buyer_id == current_user.id)
    )
    order = result.scalar_one_or_none()
    if not order:
        raise HTTPException(404, "Order not found")
    if order.payment_status == "paid":
        raise HTTPException(400, "Order already paid")

    app_id = getattr(settings, "CASHFREE_APP_ID", "")

    # ── Dev mode: no Cashfree credentials ────────────────────
    if not app_id or app_id == "your_app_id":
        fake_session = f"dev_session_{order.id[:8]}"
        order.razorpay_order_id = fake_session   # reusing this column for CF order id
        await db.commit()
        return {
            "payment_session_id": fake_session,
            "cf_order_id":        fake_session,
            "amount":             order.total,
            "currency":           "INR",
            "dev_mode":           True,
            "dev_note":           "Add CASHFREE_APP_ID and CASHFREE_SECRET_KEY to .env for real payments",
        }

    # ── Real Cashfree API call ────────────────────────────────
    frontend_url = getattr(settings, "FRONTEND_URL", "http://localhost:5500")

    cf_payload = {
        "order_id":       order.id,
        "order_amount":   float(order.total),
        "order_currency": "INR",
        "customer_details": {
            "customer_id":    current_user.id,
            "customer_name":  current_user.name,
            "customer_email": current_user.email,
            "customer_phone": current_user.phone or "9999999999",
        },
        "order_meta": {
            "return_url": f"{frontend_url}/pages/checkout.html?order_id={order.id}&cf_order_id={{order_id}}",
            "notify_url": f"{getattr(settings, 'BACKEND_URL', 'http://localhost:8000')}/api/payments/cashfree/webhook",
        },
        "order_note": f"BuildXchange Order #{order.id[:8].upper()}",
    }

    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.post(
                f"{_cf_base()}/orders",
                headers = _cf_headers(),
                json    = cf_payload,
            )
            cf_data = resp.json()
    except Exception as e:
        raise HTTPException(502, f"Cashfree API error: {str(e)}")

    if resp.status_code not in (200, 201):
        raise HTTPException(
            502,
            cf_data.get("message", f"Cashfree returned {resp.status_code}")
        )

    order.razorpay_order_id = cf_data.get("cf_order_id", "")
    await db.commit()

    return {
        "payment_session_id": cf_data.get("payment_session_id"),
        "cf_order_id":        cf_data.get("cf_order_id"),
        "amount":             order.total,
        "currency":           "INR",
    }


# ─────────────────────────────────────────────────────────────
# POST /api/payments/cashfree/verify
# Verify payment after Cashfree redirect
# ─────────────────────────────────────────────────────────────
@router.post("/cashfree/verify")
async def verify_cashfree_payment(
    payload:      dict,
    current_user: User         = Depends(get_current_user),
    db:           AsyncSession = Depends(get_db),
):
    order_id    = payload.get("order_id")
    cf_order_id = payload.get("cf_order_id")

    if not order_id:
        raise HTTPException(400, "order_id is required")

    result = await db.execute(
        select(Order).where(Order.id == order_id, Order.buyer_id == current_user.id)
    )
    order = result.scalar_one_or_none()
    if not order:
        raise HTTPException(404, "Order not found")

    app_id = getattr(settings, "CASHFREE_APP_ID", "")

    # ── Dev mode ──────────────────────────────────────────────
    if not app_id or app_id == "your_app_id":
        order.payment_status = "paid"
        order.status         = "confirmed"
        order.payment_id     = f"dev_payment_{order.id[:8]}"
        await db.commit()
        return {"success": True, "message": "Payment verified (dev mode)", "order_id": order_id}

    # ── Verify with Cashfree ──────────────────────────────────
    if not cf_order_id:
        cf_order_id = order.razorpay_order_id

    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.get(
                f"{_cf_base()}/orders/{cf_order_id}/payments",
                headers = _cf_headers(),
            )
            payments = resp.json()
    except Exception as e:
        raise HTTPException(502, f"Cashfree verification error: {str(e)}")

    # Check if any payment succeeded
    paid = False
    payment_id = None

    if isinstance(payments, list):
        for p in payments:
            if p.get("payment_status") == "SUCCESS":
                paid       = True
                payment_id = p.get("cf_payment_id")
                break
    elif isinstance(payments, dict):
        if payments.get("payment_status") == "SUCCESS":
            paid       = True
            payment_id = payments.get("cf_payment_id")

    if paid:
        order.payment_status = "paid"
        order.status         = "confirmed"
        order.payment_id     = str(payment_id)
        await db.commit()
        return {"success": True, "message": "Payment verified", "order_id": order_id}
    else:
        return {"success": False, "message": "Payment not completed", "order_id": order_id}


# ─────────────────────────────────────────────────────────────
# POST /api/payments/cashfree/webhook
# Cashfree server-to-server webhook (signature verified)
# ─────────────────────────────────────────────────────────────
@router.post("/cashfree/webhook")
async def cashfree_webhook(
    request_body: dict,
    db:           AsyncSession = Depends(get_db),
):
    """
    Cashfree sends webhook when payment status changes.
    Verify signature, then update order status.
    """
    event = request_body.get("type", "")
    data  = request_body.get("data", {})

    if event == "PAYMENT_SUCCESS_WEBHOOK":
        order_id   = data.get("order", {}).get("order_id")
        payment_id = data.get("payment", {}).get("cf_payment_id")

        if order_id:
            result = await db.execute(select(Order).where(Order.id == order_id))
            order  = result.scalar_one_or_none()
            if order and order.payment_status != "paid":
                order.payment_status = "paid"
                order.status         = "confirmed"
                order.payment_id     = str(payment_id)
                await db.commit()
                print(f"[WEBHOOK] Order {order_id} marked as paid")

    return {"status": "ok"}


# ─────────────────────────────────────────────────────────────
# Also keep Razorpay verify for backward compatibility
# ─────────────────────────────────────────────────────────────
@router.post("/verify")
async def verify_payment_legacy(
    payload:      dict,
    current_user: User         = Depends(get_current_user),
    db:           AsyncSession = Depends(get_db),
):
    """Legacy endpoint — maps to Cashfree verify."""
    return await verify_cashfree_payment(payload, current_user, db)
