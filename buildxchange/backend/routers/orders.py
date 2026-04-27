from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from core.database     import get_db
from core.dependencies import get_current_user, require_roles
from models.user       import User
from models.order      import Order
from models.order_item import OrderItem
from models.listing    import Listing
from models.delivery   import Delivery
from models.site       import ConstructionSite
from schemas.order     import OrderCreate, OrderResponse, OrderTrackResponse

router = APIRouter()

VALID_STATUSES = ("pending","confirmed","packed","assigned","in_transit","delivered","cancelled")


def _order_to_dict(order: Order) -> dict:
    return {
        "id":                    order.id,
        "buyer_id":              order.buyer_id,
        "buyer_name":            order.buyer.name     if order.buyer else None,
        "site_id":               order.site_id,
        "site_name":             order.site.name      if order.site  else None,
        "status":                order.status,
        "subtotal":              order.subtotal,
        "delivery_cost":         order.delivery_cost,
        "gst_amount":            order.gst_amount,
        "total":                 order.total,
        "savings":               order.savings,
        "payment_status":        order.payment_status,
        "payment_id":            order.payment_id,
        "razorpay_order_id":     order.razorpay_order_id,
        "delivery_instructions": order.delivery_instructions,
        "status_timestamps":     order.status_timestamps,
        "items": [
            {"id": i.id, "listing_id": i.listing_id, "name": i.name,
             "quantity": i.quantity, "unit_price": i.unit_price, "unit": i.unit}
            for i in (order.items or [])
        ],
        "created_at": order.created_at,
        "updated_at": order.updated_at,
    }


# ── POST /api/orders ──────────────────────────────────────────────────────────
@router.post("", status_code=201)
async def place_order(
    payload:      OrderCreate,
    current_user: User         = Depends(require_roles("buyer")),
    db:           AsyncSession = Depends(get_db),
):
    if not payload.items:
        raise HTTPException(400, "Order must have at least one item")

    # Fetch all listings
    listing_ids = [i.listing_id for i in payload.items]
    result      = await db.execute(select(Listing).where(Listing.id.in_(listing_ids)))
    listing_map = {l.id: l for l in result.scalars().all()}

    subtotal = 0.0
    savings  = 0.0
    items_to_create = []

    for item in payload.items:
        listing = listing_map.get(item.listing_id)
        if not listing:
            raise HTTPException(400, f"Listing {item.listing_id} not found")
        if not listing.is_active:
            raise HTTPException(400, f"Listing '{listing.name}' is no longer available")
        if listing.quantity < item.quantity:
            raise HTTPException(400, f"Insufficient stock for '{listing.name}'")

        line_total = listing.price * item.quantity
        subtotal  += line_total
        if listing.market_price and listing.market_price > listing.price:
            savings += (listing.market_price - listing.price) * item.quantity

        items_to_create.append({
            "listing_id": listing.id,
            "seller_id":  listing.seller_id,
            "name":       listing.name,
            "quantity":   item.quantity,
            "unit_price": listing.price,
            "unit":       listing.unit,
        })

    gst_amount    = round(subtotal * 0.18, 2)
    delivery_cost = payload.delivery_cost
    total         = round(subtotal + gst_amount + delivery_cost, 2)
    now           = datetime.now(timezone.utc)

    # Create order
    order = Order(
        buyer_id              = current_user.id,
        site_id               = payload.site_id,
        status                = "pending",
        subtotal              = round(subtotal, 2),
        delivery_cost         = delivery_cost,
        gst_amount            = gst_amount,
        total                 = total,
        savings               = round(savings, 2),
        delivery_instructions = payload.delivery_instructions,
        status_timestamps     = {"pending": now.isoformat()},
    )
    db.add(order)
    await db.flush()

    # Create order items and decrement stock
    for item_data in items_to_create:
        db.add(OrderItem(order_id=order.id, **item_data))
        l = listing_map[item_data["listing_id"]]
        l.quantity   -= item_data["quantity"]
        l.total_sold += item_data["quantity"]

    # Create delivery record
    site_addr = ""
    drop_lat  = drop_lng = None
    if payload.site_id:
        site_result = await db.execute(select(ConstructionSite).where(ConstructionSite.id == payload.site_id))
        site        = site_result.scalar_one_or_none()
        if site:
            site_addr = site.address
            drop_lat  = site.lat
            drop_lng  = site.lng

    db.add(Delivery(
        order_id       = order.id,
        pickup_address = "Seller Location",
        drop_address   = site_addr or "Buyer Site",
        drop_lat       = drop_lat,
        drop_lng       = drop_lng,
        charge         = delivery_cost,
    ))

    await db.commit()

    # Reload with relationships
    final = await db.execute(
        select(Order)
        .options(selectinload(Order.buyer), selectinload(Order.site),
                 selectinload(Order.items), selectinload(Order.delivery))
        .where(Order.id == order.id)
    )
    order = final.scalar_one()
    return {"data": _order_to_dict(order)}


# ── GET /api/orders/mine ──────────────────────────────────────────────────────
@router.get("/mine")
async def get_my_orders(
    current_user: User         = Depends(require_roles("buyer")),
    db:           AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Order)
        .options(selectinload(Order.buyer), selectinload(Order.site), selectinload(Order.items))
        .where(Order.buyer_id == current_user.id)
        .order_by(Order.created_at.desc())
    )
    orders = result.scalars().all()
    return {"data": [_order_to_dict(o) for o in orders]}


# ── GET /api/orders/seller ────────────────────────────────────────────────────
@router.get("/seller")
async def get_seller_orders(
    current_user: User         = Depends(require_roles("seller", "surplus_seller")),
    db:           AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Order)
        .options(selectinload(Order.buyer), selectinload(Order.site), selectinload(Order.items))
        .join(OrderItem, OrderItem.order_id == Order.id)
        .where(OrderItem.seller_id == current_user.id)
        .distinct()
        .order_by(Order.created_at.desc())
    )
    orders = result.scalars().all()
    return {"data": [_order_to_dict(o) for o in orders]}


# ── GET /api/orders/{id} ──────────────────────────────────────────────────────
@router.get("/{order_id}")
async def get_order(
    order_id:     str,
    current_user: User         = Depends(get_current_user),
    db:           AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Order)
        .options(selectinload(Order.buyer), selectinload(Order.site),
                 selectinload(Order.items), selectinload(Order.delivery))
        .where(Order.id == order_id)
    )
    order = result.scalar_one_or_none()
    if not order:
        raise HTTPException(404, "Order not found")
    return {"data": _order_to_dict(order)}


# ── GET /api/orders/{id}/track ────────────────────────────────────────────────
@router.get("/{order_id}/track")
async def track_order(
    order_id:     str,
    current_user: User         = Depends(get_current_user),
    db:           AsyncSession = Depends(get_db),
):
    from sqlalchemy.orm import joinedload
    result = await db.execute(
        select(Order)
        .options(
            selectinload(Order.buyer), selectinload(Order.site),
            selectinload(Order.items),
            selectinload(Order.delivery).selectinload(Delivery.transporter),
        )
        .where(Order.id == order_id)
    )
    order = result.scalar_one_or_none()
    if not order:
        raise HTTPException(404, "Order not found")

    d = order.delivery
    base = _order_to_dict(order)
    base.update({
        "transporter_name":  d.transporter.name         if d and d.transporter else None,
        "transporter_phone": d.transporter.phone        if d and d.transporter else None,
        "vehicle_number":    d.transporter.vehicle_number if d and d.transporter else None,
        "pickup_address":    d.pickup_address            if d else None,
        "drop_address":      d.drop_address              if d else None,
        "pickup_lat":        d.pickup_lat                if d else None,
        "pickup_lng":        d.pickup_lng                if d else None,
        "drop_lat":          d.drop_lat                  if d else None,
        "drop_lng":          d.drop_lng                  if d else None,
        "estimated_delivery": d.estimated_delivery       if d else None,
    })
    return {"data": base}


# ── PUT /api/orders/{id}/status ───────────────────────────────────────────────
@router.put("/{order_id}/status")
async def update_order_status(
    order_id:     str,
    payload:      dict,
    current_user: User         = Depends(get_current_user),
    db:           AsyncSession = Depends(get_db),
):
    new_status = payload.get("status")
    if new_status not in VALID_STATUSES:
        raise HTTPException(400, f"Invalid status. Must be one of: {', '.join(VALID_STATUSES)}")

    result = await db.execute(select(Order).where(Order.id == order_id))
    order  = result.scalar_one_or_none()
    if not order:
        raise HTTPException(404, "Order not found")

    order.status = new_status
    ts = order.status_timestamps or {}
    ts[new_status] = datetime.now(timezone.utc).isoformat()
    order.status_timestamps = ts
    await db.commit()
    return {"message": f"Order status updated to {new_status}"}
