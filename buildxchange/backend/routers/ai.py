from typing import Optional
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from core.database   import get_db
from models.listing  import Listing
from models.category import Category
from models.site     import ConstructionSite
from services.geo_service import haversine, estimate_delivery_cost

router = APIRouter()

# Scoring weights
W_PRICE    = 0.35
W_DISTANCE = 0.30
W_DELIVERY = 0.20
W_CONDITION= 0.10
W_RATING   = 0.05

CONDITION_SCORE = {
    "new":              1.00,
    "surplus_good":     0.85,
    "surplus_fair":     0.70,
    "surplus_damaged":  0.55,
    "surplus":          0.80,
}


def _score(listing: Listing, source_price: float, buyer_lat: float, buyer_lng: float) -> dict:
    """Compute composite AI score for one listing."""
    price_score    = max(0.0, 1.0 - (listing.price / source_price)) if source_price else 0

    distance_km    = None
    distance_score = 0.5
    delivery_cost  = 200.0
    if listing.lat and listing.lng:
        distance_km    = haversine(buyer_lat, buyer_lng, listing.lat, listing.lng)
        distance_score = max(0.0, 1.0 - (distance_km / 50))
        delivery_cost  = estimate_delivery_cost(distance_km)
    delivery_score = max(0.0, 1.0 - (delivery_cost / 2000))

    cond_detail    = listing.condition_detail or listing.condition
    condition_score = CONDITION_SCORE.get(cond_detail, 0.8)
    rating_score    = (listing.seller.avg_rating or 4.0) / 5.0 if listing.seller else 0.8

    composite = (
        W_PRICE     * price_score     +
        W_DISTANCE  * distance_score  +
        W_DELIVERY  * delivery_score  +
        W_CONDITION * condition_score +
        W_RATING    * rating_score
    )

    return {
        "id":              listing.id,
        "name":            listing.name,
        "price":           listing.price,
        "unit":            listing.unit,
        "quantity":        listing.quantity,
        "condition":       listing.condition,
        "image_urls":      listing.image_url_list,
        "seller_name":     listing.seller.name if listing.seller else None,
        "seller_rating":   listing.seller.avg_rating if listing.seller else None,
        "lat":             listing.lat,
        "lng":             listing.lng,
        "distance_km":     round(distance_km, 2)   if distance_km  is not None else None,
        "delivery_cost":   round(delivery_cost, 0),
        "savings":         round(max(0, source_price - listing.price), 2),
        "ai_score":        round(composite * 100),
        "score_breakdown": {
            "price":     round(price_score, 3),
            "distance":  round(distance_score, 3),
            "delivery":  round(delivery_score, 3),
            "condition": round(condition_score, 3),
            "rating":    round(rating_score, 3),
        },
    }


# ── GET /api/ai/recommend ─────────────────────────────────────────────────────
@router.get("/recommend")
async def recommend(
    listing_id:    str,
    buyer_site_id: Optional[str]   = Query(None),
    buyer_lat:     Optional[float] = Query(18.5204),
    buyer_lng:     Optional[float] = Query(73.8567),
    max_results:   int             = Query(3, le=10),
    db:            AsyncSession    = Depends(get_db),
):
    # Load source listing
    source_result = await db.execute(
        select(Listing).where(Listing.id == listing_id)
    )
    source = source_result.scalar_one_or_none()
    if not source:
        raise HTTPException(404, "Source listing not found")

    # Resolve buyer location from site
    lat = buyer_lat
    lng = buyer_lng
    if buyer_site_id:
        site_result = await db.execute(
            select(ConstructionSite).where(ConstructionSite.id == buyer_site_id)
        )
        site = site_result.scalar_one_or_none()
        if site and site.lat:
            lat = site.lat
            lng = site.lng

    # Fetch candidates — same category, cheaper, active, not the same listing
    candidates_result = await db.execute(
        select(Listing)
        .options(selectinload(Listing.seller))
        .where(
            Listing.category_id == source.category_id,
            Listing.id          != listing_id,
            Listing.is_active   == True,
            Listing.price       <= source.price * 1.1,
            Listing.quantity    > 0,
        )
        .limit(30)
    )
    candidates = candidates_result.scalars().all()

    if not candidates:
        return {"data": [], "source_price": source.price}

    scored = [_score(c, source.price, lat, lng) for c in candidates]
    scored.sort(key=lambda x: x["ai_score"], reverse=True)

    return {
        "data":           scored[:max_results],
        "source_price":   source.price,
        "buyer_location": {"lat": lat, "lng": lng},
    }


# ── GET /api/ai/smart-search ──────────────────────────────────────────────────
@router.get("/smart-search")
async def smart_search(
    q:   str,
    lat: float = Query(18.5204),
    lng: float = Query(73.8567),
    db:  AsyncSession = Depends(get_db),
):
    like = f"%{q}%"
    result = await db.execute(
        select(Listing)
        .options(selectinload(Listing.seller), selectinload(Listing.category))
        .where(
            (Listing.name.ilike(like)) |
            (Listing.description.ilike(like)) |
            (Listing.brand.ilike(like)),
            Listing.is_active == True,
        )
        .limit(20)
    )
    listings = result.scalars().all()

    # Score and sort by distance + relevance
    enriched = []
    for l in listings:
        d = haversine(lat, lng, l.lat, l.lng) if l.lat and l.lng else 999
        cost = estimate_delivery_cost(d) if d < 999 else 0
        enriched.append({
            "id":            l.id,
            "name":          l.name,
            "price":         l.price,
            "unit":          l.unit,
            "quantity":      l.quantity,
            "condition":     l.condition,
            "image_urls":    l.image_url_list,
            "seller_name":   l.seller.name if l.seller else None,
            "category_name": l.category.name if l.category else None,
            "category_icon": l.category.icon if l.category else "📦",
            "distance_km":   round(d, 2) if d < 999 else None,
            "delivery_cost": round(cost, 0),
        })

    enriched.sort(key=lambda x: (x["distance_km"] is None, x["distance_km"] or 0))
    return {"data": enriched}


# ── GET /api/ai/price-suggestion ──────────────────────────────────────────────
@router.get("/price-suggestion")
async def price_suggestion(
    category:  str,
    condition: str = "new",
    db:        AsyncSession = Depends(get_db),
):
    """Return suggested price range based on existing listings in same category."""
    from sqlalchemy import func as sqlfunc

    cat_result = await db.execute(
        select(Category).where(Category.slug == category)
    )
    cat = cat_result.scalar_one_or_none()
    if not cat:
        return {"data": {"min": 0, "max": 0, "avg": 0, "suggested": 0}}

    result = await db.execute(
        select(
            sqlfunc.min(Listing.price).label("min_price"),
            sqlfunc.max(Listing.price).label("max_price"),
            sqlfunc.avg(Listing.price).label("avg_price"),
            sqlfunc.count(Listing.id).label("count"),
        )
        .where(
            Listing.category_id == cat.id,
            Listing.condition   == condition,
            Listing.is_active   == True,
        )
    )
    row = result.one()
    avg = float(row.avg_price or 0)
    # For surplus, suggest 70–80% of avg
    suggested = round(avg * (0.75 if condition == "surplus" else 1.0), 2)

    return {
        "data": {
            "min":       float(row.min_price or 0),
            "max":       float(row.max_price or 0),
            "avg":       round(avg, 2),
            "suggested": suggested,
            "count":     int(row.count or 0),
        }
    }
