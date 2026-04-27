from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from core.database     import get_db
from core.dependencies import get_current_user, require_roles
from models.user       import User
from models.delivery   import Delivery
from models.order      import Order
from schemas.transport import DeliveryQuoteRequest, DeliveryQuoteResponse
from services.geo_service import haversine, estimate_delivery_cost

router = APIRouter()


# ── POST /api/transport/quote ─────────────────────────────────────────────────
@router.post("/quote", response_model=DeliveryQuoteResponse)
async def get_quote(payload: DeliveryQuoteRequest):
    distance = haversine(payload.from_lat, payload.from_lng, payload.to_lat, payload.to_lng)
    charge   = estimate_delivery_cost(distance, payload.weight_kg)
    return DeliveryQuoteResponse(
        distance_km = round(distance, 2),
        weight_kg   = payload.weight_kg,
        charge      = charge,
    )


# ── GET /api/transport/requests ───────────────────────────────────────────────
@router.get("/requests")
async def get_available_requests(
    current_user: User         = Depends(require_roles("transporter")),
    db:           AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Delivery)
        .options(selectinload(Delivery.order).selectinload(Order.buyer))
        .where(Delivery.transporter_id == None, Delivery.status == "pending")
        .order_by(Delivery.created_at.desc())
        .limit(20)
    )
    deliveries = result.scalars().all()

    data = []
    for d in deliveries:
        data.append({
            "id":            d.id,
            "order_id":      d.order_id,
            "pickup_address": d.pickup_address,
            "drop_address":   d.drop_address,
            "pickup_lat":    d.pickup_lat,
            "pickup_lng":    d.pickup_lng,
            "drop_lat":      d.drop_lat,
            "drop_lng":      d.drop_lng,
            "distance_km":   d.distance_km,
            "weight_kg":     d.weight_kg,
            "charge":        d.charge,
            "order_total":   d.order.total if d.order else 0,
            "buyer_name":    d.order.buyer.name if d.order and d.order.buyer else None,
            "created_at":    d.created_at,
            "est_hours":     round((d.distance_km or 10) / 30, 1),
        })
    return {"data": data}


# ── POST /api/transport/deliveries/{id}/accept ────────────────────────────────
@router.post("/deliveries/{delivery_id}/accept")
async def accept_delivery(
    delivery_id:  str,
    current_user: User         = Depends(require_roles("transporter")),
    db:           AsyncSession = Depends(get_db),
):
    result   = await db.execute(
        select(Delivery).where(Delivery.id == delivery_id, Delivery.transporter_id == None)
    )
    delivery = result.scalar_one_or_none()
    if not delivery:
        raise HTTPException(400, "Delivery not available or already assigned")

    delivery.transporter_id = current_user.id
    delivery.status         = "assigned"
    delivery.assigned_at    = datetime.now(timezone.utc)

    # Update parent order
    order_result = await db.execute(select(Order).where(Order.id == delivery.order_id))
    order        = order_result.scalar_one_or_none()
    if order:
        order.status = "assigned"
        ts = order.status_timestamps or {}
        ts["assigned"] = datetime.now(timezone.utc).isoformat()
        order.status_timestamps = ts

    await db.commit()
    return {"message": "Delivery accepted"}


# ── GET /api/transport/deliveries/mine ───────────────────────────────────────
@router.get("/deliveries/mine")
async def get_my_deliveries(
    current_user: User         = Depends(require_roles("transporter")),
    db:           AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Delivery)
        .options(selectinload(Delivery.order))
        .where(Delivery.transporter_id == current_user.id)
        .order_by(Delivery.created_at.desc())
    )
    deliveries = result.scalars().all()

    data = []
    for d in deliveries:
        data.append({
            "id":              d.id,
            "order_id":        d.order_id,
            "pickup_address":  d.pickup_address,
            "drop_address":    d.drop_address,
            "distance_km":     d.distance_km,
            "weight_kg":       d.weight_kg,
            "charge":          d.charge,
            "status":          d.status,
            "order_total":     d.order.total if d.order else 0,
            "estimated_delivery": d.estimated_delivery,
            "completed_at":    d.completed_at,
            "created_at":      d.created_at,
        })
    return {"data": data}


# ── PUT /api/transport/deliveries/{id}/status ─────────────────────────────────
@router.put("/deliveries/{delivery_id}/status")
async def update_delivery_status(
    delivery_id:  str,
    payload:      dict,
    current_user: User         = Depends(require_roles("transporter")),
    db:           AsyncSession = Depends(get_db),
):
    new_status = payload.get("status")
    if new_status not in ("in_transit", "delivered"):
        raise HTTPException(400, "Status must be 'in_transit' or 'delivered'")

    result   = await db.execute(
        select(Delivery).where(Delivery.id == delivery_id, Delivery.transporter_id == current_user.id)
    )
    delivery = result.scalar_one_or_none()
    if not delivery:
        raise HTTPException(404, "Delivery not found")

    delivery.status = new_status
    if new_status == "delivered":
        delivery.completed_at = datetime.now(timezone.utc)

    # Mirror to order
    order_result = await db.execute(select(Order).where(Order.id == delivery.order_id))
    order        = order_result.scalar_one_or_none()
    if order:
        order.status = new_status
        ts = order.status_timestamps or {}
        ts[new_status] = datetime.now(timezone.utc).isoformat()
        order.status_timestamps = ts

    await db.commit()
    return {"message": f"Status updated to {new_status}"}


# ── PUT /api/transport/availability ──────────────────────────────────────────
@router.put("/availability")
async def set_availability(
    payload:      dict,
    current_user: User         = Depends(require_roles("transporter")),
    db:           AsyncSession = Depends(get_db),
):
    available = payload.get("available", True)
    current_user.is_active = available
    await db.commit()
    return {"message": f"You are now {'available' if available else 'unavailable'}"}
