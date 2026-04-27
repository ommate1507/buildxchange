# ============================================
# BuildXchange — AI Recommendation Microservice
# FastAPI + Python
# Run: uvicorn main:app --port 5001 --reload
# ============================================

from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
import asyncpg
import os
import math
from typing import Optional
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(title="BuildXchange AI Service", version="1.0.0")

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

DB_URL = f"postgresql://{os.getenv('DB_USER','postgres')}:{os.getenv('DB_PASSWORD','')}@{os.getenv('DB_HOST','localhost')}/{os.getenv('DB_NAME','buildxchange')}"

# ─── Scoring weights ───────────────────────────────────────────────────────────
W_PRICE    = 0.35   # Price savings vs source listing
W_DISTANCE = 0.30   # Proximity to buyer site
W_DELIVERY = 0.20   # Estimated delivery cost
W_CONDITION= 0.10   # Material condition
W_RATING   = 0.05   # Seller rating

CONDITION_SCORE = {
    "new":              1.00,
    "surplus_good":     0.85,
    "surplus_fair":     0.70,
    "surplus_damaged":  0.55,
    "surplus":          0.80,   # generic surplus
}

DELIVERY_RATE_PER_KM  = 12    # ₹/km
DELIVERY_BASE_CHARGE  = 150   # ₹ base
DELIVERY_RATE_PER_KG  = 0.05  # ₹/kg

# ─── Helpers ──────────────────────────────────────────────────────────────────
def haversine(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Distance in km between two lat/lng points."""
    R = 6371
    dlat = math.radians(lat2 - lat1)
    dlng = math.radians(lng2 - lng1)
    a = math.sin(dlat/2)**2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlng/2)**2
    return R * 2 * math.asin(math.sqrt(a))

def estimate_delivery_cost(distance_km: float, weight_kg: float = 100) -> float:
    return DELIVERY_BASE_CHARGE + distance_km * DELIVERY_RATE_PER_KM + weight_kg * DELIVERY_RATE_PER_KG

def normalise_inverse(value: float, max_value: float) -> float:
    """Higher value → lower score (used for price, distance, delivery cost)."""
    if max_value == 0:
        return 1.0
    return max(0.0, 1.0 - (value / max_value))

def score_listing(listing: dict, source_price: float, buyer_lat: float, buyer_lng: float) -> dict:
    """Compute composite recommendation score for a listing."""
    # Price savings score (0–1)
    price_ratio   = listing["price"] / source_price if source_price > 0 else 1
    price_score   = max(0.0, 1.0 - price_ratio)  # 0 if same price, positive if cheaper

    # Distance score (normalised over 50km)
    distance_km   = haversine(buyer_lat, buyer_lng, listing.get("lat", buyer_lat), listing.get("lng", buyer_lng))
    distance_score = normalise_inverse(distance_km, 50)

    # Delivery cost score (normalised over ₹2000)
    delivery_cost  = estimate_delivery_cost(distance_km)
    delivery_score = normalise_inverse(delivery_cost, 2000)

    # Condition score
    condition_score = CONDITION_SCORE.get(listing.get("condition_detail") or listing.get("condition","new"), 0.8)

    # Seller rating score (normalised over 5)
    rating_score = (listing.get("seller_rating") or 4.0) / 5.0

    # Weighted composite
    composite = (
        W_PRICE    * price_score    +
        W_DISTANCE * distance_score +
        W_DELIVERY * delivery_score +
        W_CONDITION* condition_score +
        W_RATING   * rating_score
    )

    savings = max(0, source_price - listing["price"])

    return {
        **listing,
        "ai_score":       round(composite * 100),
        "distance_km":    round(distance_km, 2),
        "delivery_cost":  round(delivery_cost),
        "savings":        round(savings, 2),
        "score_breakdown": {
            "price_score":    round(price_score, 3),
            "distance_score": round(distance_score, 3),
            "delivery_score": round(delivery_score, 3),
            "condition_score":round(condition_score, 3),
            "rating_score":   round(rating_score, 3),
        }
    }

# ─── Routes ───────────────────────────────────────────────────────────────────
@app.get("/health")
def health():
    return {"status": "ok", "service": "buildxchange-ai"}

@app.get("/recommend")
async def recommend(
    listing_id:    str,
    buyer_site_id: Optional[str] = Query(default=None),
    buyer_lat:     Optional[float] = Query(default=18.5204),
    buyer_lng:     Optional[float] = Query(default=73.8567),
    max_results:   int = Query(default=3, le=10),
):
    """
    Return ranked alternative listings for a given listing_id.
    Scores by: price savings, distance, delivery cost, condition, seller rating.
    """
    conn = await asyncpg.connect(DB_URL)
    try:
        # Fetch source listing
        source = await conn.fetchrow(
            "SELECT id, price, lat, lng, category_id FROM listings WHERE id = $1",
            listing_id
        )
        if not source:
            return {"data": [], "message": "Source listing not found"}

        # Resolve buyer location from site if provided
        lat, lng = buyer_lat, buyer_lng
        if buyer_site_id:
            site = await conn.fetchrow("SELECT lat, lng FROM construction_sites WHERE id = $1", buyer_site_id)
            if site and site["lat"]:
                lat, lng = float(site["lat"]), float(site["lng"])

        # Fetch candidate alternatives (same category, cheaper, active)
        candidates = await conn.fetch("""
            SELECT l.id, l.name, l.price, l.unit, l.quantity, l.condition,
                   l.condition_detail, l.image_urls, l.lat, l.lng, l.market_price,
                   u.name AS seller_name, u.avg_rating AS seller_rating, u.role AS seller_type
            FROM listings l
            JOIN users u ON u.id = l.seller_id
            WHERE l.category_id = $1
              AND l.id != $2
              AND l.is_active = true
              AND l.price <= $3 * 1.1
              AND l.quantity > 0
            ORDER BY l.price ASC
            LIMIT 20
        """, source["category_id"], listing_id, float(source["price"]))

        if not candidates:
            return {"data": []}

        # Score and rank
        scored = [
            score_listing(dict(c), float(source["price"]), lat, lng)
            for c in candidates
        ]
        scored.sort(key=lambda x: x["ai_score"], reverse=True)

        return {
            "data":           scored[:max_results],
            "source_price":   float(source["price"]),
            "buyer_location": {"lat": lat, "lng": lng},
        }

    finally:
        await conn.close()


@app.get("/smart-search")
async def smart_search(
    q:   str,
    lat: float = Query(default=18.5204),
    lng: float = Query(default=73.8567),
):
    """Semantic search with location scoring."""
    conn = await asyncpg.connect(DB_URL)
    try:
        rows = await conn.fetch("""
            SELECT l.*, u.name AS seller_name, u.avg_rating AS seller_rating,
              ROUND((6371 * acos(
                cos(radians($1))*cos(radians(l.lat))*cos(radians(l.lng)-radians($2)) +
                sin(radians($1))*sin(radians(l.lat))
              ))::numeric, 2) AS distance_km
            FROM listings l JOIN users u ON u.id = l.seller_id
            WHERE (l.name ILIKE $3 OR l.description ILIKE $3) AND l.is_active = true
            ORDER BY distance_km ASC LIMIT 10
        """, lat, lng, f"%{q}%")

        results = [score_listing(dict(r), r["price"], lat, lng) for r in rows]
        results.sort(key=lambda x: x["ai_score"], reverse=True)
        return {"data": results}
    finally:
        await conn.close()
