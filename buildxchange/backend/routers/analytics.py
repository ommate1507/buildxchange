from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from datetime import datetime, timezone, timedelta
from typing import Optional

from core.database     import get_db
from core.dependencies import require_roles
from models.user       import User
from models.order      import Order
from models.order_item import OrderItem
from models.listing    import Listing

router = APIRouter()


# ── GET /api/analytics/summary ───────────────────────────────────────────────
@router.get("/summary")
async def get_summary(
    current_user: User         = Depends(require_roles("seller", "surplus_seller")),
    db:           AsyncSession = Depends(get_db),
):
    now        = datetime.now(timezone.utc)
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    last_month  = (month_start - timedelta(days=1)).replace(day=1)

    # Total revenue (all paid orders containing this seller's items)
    total_rev_result = await db.execute(
        select(func.coalesce(func.sum(OrderItem.quantity * OrderItem.unit_price), 0))
        .join(Order, Order.id == OrderItem.order_id)
        .where(OrderItem.seller_id == current_user.id,
               Order.payment_status == "paid")
    )
    total_revenue = float(total_rev_result.scalar() or 0)

    # This month revenue
    month_rev_result = await db.execute(
        select(func.coalesce(func.sum(OrderItem.quantity * OrderItem.unit_price), 0))
        .join(Order, Order.id == OrderItem.order_id)
        .where(OrderItem.seller_id == current_user.id,
               Order.payment_status == "paid",
               Order.created_at >= month_start)
    )
    month_revenue = float(month_rev_result.scalar() or 0)

    # Last month revenue (for % change)
    last_rev_result = await db.execute(
        select(func.coalesce(func.sum(OrderItem.quantity * OrderItem.unit_price), 0))
        .join(Order, Order.id == OrderItem.order_id)
        .where(OrderItem.seller_id == current_user.id,
               Order.payment_status == "paid",
               Order.created_at >= last_month,
               Order.created_at < month_start)
    )
    last_revenue = float(last_rev_result.scalar() or 0)
    change_pct   = ((month_revenue - last_revenue) / last_revenue * 100) if last_revenue else 0

    # Order counts
    total_orders_result = await db.execute(
        select(func.count(func.distinct(Order.id)))
        .join(OrderItem, OrderItem.order_id == Order.id)
        .where(OrderItem.seller_id == current_user.id)
    )
    total_orders = int(total_orders_result.scalar() or 0)

    month_orders_result = await db.execute(
        select(func.count(func.distinct(Order.id)))
        .join(OrderItem, OrderItem.order_id == Order.id)
        .where(OrderItem.seller_id == current_user.id,
               Order.created_at >= month_start)
    )
    month_orders = int(month_orders_result.scalar() or 0)

    pending_result = await db.execute(
        select(func.count(func.distinct(Order.id)))
        .join(OrderItem, OrderItem.order_id == Order.id)
        .where(OrderItem.seller_id == current_user.id,
               Order.status == "pending")
    )
    pending_orders = int(pending_result.scalar() or 0)

    # Active listings
    listings_result = await db.execute(
        select(func.count(Listing.id))
        .where(Listing.seller_id == current_user.id,
               Listing.is_active == True)
    )
    active_listings = int(listings_result.scalar() or 0)

    # Monthly revenue last 7 months
    monthly = []
    for i in range(6, -1, -1):
        m_start = (now.replace(day=1) - timedelta(days=i * 30)).replace(
            day=1, hour=0, minute=0, second=0, microsecond=0
        )
        m_end = (m_start + timedelta(days=32)).replace(day=1)
        rev_result = await db.execute(
            select(func.coalesce(func.sum(OrderItem.quantity * OrderItem.unit_price), 0))
            .join(Order, Order.id == OrderItem.order_id)
            .where(OrderItem.seller_id == current_user.id,
                   Order.payment_status == "paid",
                   Order.created_at >= m_start,
                   Order.created_at < m_end)
        )
        monthly.append({
            "month":  m_start.strftime("%b"),
            "amount": float(rev_result.scalar() or 0),
        })

    return {
        "data": {
            "total_revenue":      round(total_revenue, 2),
            "month_revenue":      round(month_revenue, 2),
            "revenue_change_pct": round(change_pct, 1),
            "total_orders":       total_orders,
            "month_orders":       month_orders,
            "pending_orders":     pending_orders,
            "active_listings":    active_listings,
            "avg_rating":         round(current_user.avg_rating or 0, 1),
            "monthly_revenue":    monthly,
        }
    }


# ── GET /api/analytics/top-products ─────────────────────────────────────────
@router.get("/top-products")
async def get_top_products(
    current_user: User         = Depends(require_roles("seller", "surplus_seller")),
    db:           AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(
            Listing.id,
            Listing.name,
            Listing.unit,
            func.coalesce(func.sum(OrderItem.quantity), 0).label("total_sold"),
            func.coalesce(
                func.sum(OrderItem.quantity * OrderItem.unit_price), 0
            ).label("revenue"),
        )
        .outerjoin(OrderItem, OrderItem.listing_id == Listing.id)
        .where(Listing.seller_id == current_user.id)
        .group_by(Listing.id, Listing.name, Listing.unit)
        .order_by(func.sum(OrderItem.quantity * OrderItem.unit_price).desc().nullslast())
        .limit(5)
    )
    rows = result.all()
    return {
        "data": [
            {
                "id":         r.id,
                "name":       r.name,
                "unit":       r.unit,
                "total_sold": float(r.total_sold),
                "revenue":    float(r.revenue),
            }
            for r in rows
        ]
    }


# ── GET /api/analytics/revenue ───────────────────────────────────────────────
@router.get("/revenue")
async def get_revenue(
    period:       Optional[str] = Query("monthly"),
    current_user: User          = Depends(require_roles("seller", "surplus_seller")),
    db:           AsyncSession  = Depends(get_db),
):
    # Returns last 12 months for 'monthly', last 7 days for 'daily'
    now    = datetime.now(timezone.utc)
    months = []

    if period == "daily":
        for i in range(6, -1, -1):
            day = now - timedelta(days=i)
            d_start = day.replace(hour=0, minute=0, second=0, microsecond=0)
            d_end   = d_start + timedelta(days=1)
            rev_r   = await db.execute(
                select(func.coalesce(func.sum(OrderItem.quantity * OrderItem.unit_price), 0))
                .join(Order, Order.id == OrderItem.order_id)
                .where(OrderItem.seller_id == current_user.id,
                       Order.payment_status == "paid",
                       Order.created_at >= d_start,
                       Order.created_at < d_end)
            )
            months.append({"month": day.strftime("%d %b"), "amount": float(rev_r.scalar() or 0)})
    else:
        for i in range(11, -1, -1):
            m_start = (now.replace(day=1) - timedelta(days=i * 30)).replace(
                day=1, hour=0, minute=0, second=0, microsecond=0
            )
            m_end = (m_start + timedelta(days=32)).replace(day=1)
            rev_r = await db.execute(
                select(func.coalesce(func.sum(OrderItem.quantity * OrderItem.unit_price), 0))
                .join(Order, Order.id == OrderItem.order_id)
                .where(OrderItem.seller_id == current_user.id,
                       Order.payment_status == "paid",
                       Order.created_at >= m_start,
                       Order.created_at < m_end)
            )
            months.append({"month": m_start.strftime("%b %Y"), "amount": float(rev_r.scalar() or 0)})

    return {"data": months}
