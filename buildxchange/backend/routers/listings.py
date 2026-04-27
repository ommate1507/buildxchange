"""
routers/listings.py — Product Listings + Multi-Image Upload

FIXES:
  - Multi-image upload stores to /uploads/products/<listing_id>/
  - Each image gets a unique filename (uuid4)
  - DB stores comma-separated URLs in image_urls TEXT column
  - Frontend receives array via listing.image_url_list property
  - Image upload does NOT require JSON content-type (uses multipart/form-data)
"""
import os
import uuid
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from core.config       import settings
from core.database     import get_db
from core.dependencies import get_current_user, require_roles
from models.user       import User
from models.listing    import Listing
from models.category   import Category
from schemas.listing   import ListingCreate, ListingUpdate
from services.geo_service import haversine, estimate_delivery_cost

router = APIRouter()

UPLOAD_DIR    = "uploads/products"
ALLOWED_TYPES = {"image/jpeg", "image/jpg", "image/png", "image/webp"}
MAX_SIZE_MB   = 5
DEFAULT_LAT   = 18.5204
DEFAULT_LNG   = 73.8567


def _listing_dict(listing: Listing, buyer_lat: float, buyer_lng: float) -> dict:
    distance_km   = None
    delivery_cost = None
    if listing.lat and listing.lng:
        distance_km   = round(haversine(buyer_lat, buyer_lng, listing.lat, listing.lng), 2)
        delivery_cost = round(estimate_delivery_cost(distance_km), 0)

    return {
        "id":               listing.id,
        "seller_id":        listing.seller_id,
        "seller_name":      listing.seller.name       if listing.seller else None,
        "seller_type":      listing.seller.role       if listing.seller else None,
        "seller_rating":    listing.seller.avg_rating if listing.seller else None,
        "category_id":      listing.category_id,
        "category_name":    listing.category.name    if listing.category else None,
        "category_icon":    listing.category.icon    if listing.category else "📦",
        "name":             listing.name,
        "description":      listing.description,
        "brand":            listing.brand,
        "condition":        listing.condition,
        "condition_detail": listing.condition_detail,
        "price":            listing.price,
        "market_price":     listing.market_price,
        "unit":             listing.unit,
        "quantity":         listing.quantity,
        "gst_rate":         listing.gst_rate,
        "image_urls":       listing.image_url_list,   # always a list
        "lat":              listing.lat,
        "lng":              listing.lng,
        "is_active":        listing.is_active,
        "total_sold":       listing.total_sold,
        "views":            listing.views,
        "distance_km":      distance_km,
        "delivery_cost":    delivery_cost,
        "created_at":       listing.created_at.isoformat(),
        "updated_at":       listing.updated_at.isoformat(),
    }


@router.get("")
async def search_listings(
    q:            Optional[str]   = Query(None),
    category:     Optional[str]   = Query(None),
    condition:    Optional[str]   = Query(None),
    price_min:    Optional[float] = Query(None),
    price_max:    Optional[float] = Query(None),
    distance_max: Optional[float] = Query(50.0),
    lat:          Optional[float] = Query(None),
    lng:          Optional[float] = Query(None),
    sort:         Optional[str]   = Query("recent"),
    page:         int             = Query(1, ge=1),
    limit:        int             = Query(12, ge=1, le=50),
    db:           AsyncSession    = Depends(get_db),
):
    buyer_lat = lat or DEFAULT_LAT
    buyer_lng = lng or DEFAULT_LNG

    stmt = (
        select(Listing)
        .options(selectinload(Listing.seller), selectinload(Listing.category))
        .where(Listing.is_active == True)
    )

    if q:
        like = f"%{q}%"
        stmt = stmt.where(
            (Listing.name.ilike(like)) |
            (Listing.description.ilike(like)) |
            (Listing.brand.ilike(like))
        )
    if condition:
        stmt = stmt.where(Listing.condition == condition)
    if price_min is not None:
        stmt = stmt.where(Listing.price >= price_min)
    if price_max is not None:
        stmt = stmt.where(Listing.price <= price_max)
    if category:
        slugs      = [s.strip() for s in category.split(",")]
        cat_result = await db.execute(select(Category).where(Category.slug.in_(slugs)))
        cat_ids    = [c.id for c in cat_result.scalars().all()]
        if cat_ids:
            stmt = stmt.where(Listing.category_id.in_(cat_ids))

    result   = await db.execute(stmt)
    listings = result.scalars().all()

    enriched = []
    for l in listings:
        if l.lat and l.lng and distance_max:
            d = haversine(buyer_lat, buyer_lng, l.lat, l.lng)
            if d > distance_max:
                continue
        enriched.append(l)

    if sort == "price_asc":
        enriched.sort(key=lambda x: x.price)
    elif sort == "price_desc":
        enriched.sort(key=lambda x: x.price, reverse=True)
    elif sort == "distance":
        def dist_key(x):
            if x.lat and x.lng:
                return haversine(buyer_lat, buyer_lng, x.lat, x.lng)
            return 9999
        enriched.sort(key=dist_key)
    else:
        enriched.sort(key=lambda x: x.created_at, reverse=True)

    total  = len(enriched)
    offset = (page - 1) * limit
    page_items = enriched[offset: offset + limit]
    data = [_listing_dict(l, buyer_lat, buyer_lng) for l in page_items]
    return {"data": data, "total": total, "page": page, "pages": -(-total // limit)}


@router.get("/mine")
async def get_my_listings(
    current_user: User         = Depends(require_roles("seller", "surplus_seller", "admin")),
    db:           AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Listing)
        .options(selectinload(Listing.seller), selectinload(Listing.category))
        .where(Listing.seller_id == current_user.id)
        .order_by(Listing.created_at.desc())
    )
    items = result.scalars().all()
    return {"data": [_listing_dict(l, DEFAULT_LAT, DEFAULT_LNG) for l in items]}


@router.get("/{listing_id}")
async def get_listing(
    listing_id: str,
    lat: Optional[float] = Query(None),
    lng: Optional[float] = Query(None),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Listing)
        .options(selectinload(Listing.seller), selectinload(Listing.category))
        .where(Listing.id == listing_id)
    )
    listing = result.scalar_one_or_none()
    if not listing:
        raise HTTPException(404, "Listing not found")
    listing.views += 1
    await db.commit()
    return _listing_dict(listing, lat or DEFAULT_LAT, lng or DEFAULT_LNG)


@router.post("", status_code=201)
async def create_listing(
    payload:      ListingCreate,
    current_user: User         = Depends(require_roles("seller", "surplus_seller", "admin")),
    db:           AsyncSession = Depends(get_db),
):
    listing = Listing(
        seller_id        = current_user.id,
        category_id      = payload.category_id,
        name             = payload.name,
        description      = payload.description,
        brand            = payload.brand,
        condition        = payload.condition,
        condition_detail = payload.condition_detail,
        price            = payload.price,
        market_price     = payload.market_price,
        unit             = payload.unit,
        quantity         = payload.quantity,
        gst_rate         = payload.gst_rate,
        lat              = payload.lat or current_user.lat,
        lng              = payload.lng or current_user.lng,
    )
    db.add(listing)
    await db.commit()
    await db.refresh(listing)
    return _listing_dict(listing, DEFAULT_LAT, DEFAULT_LNG)


@router.put("/{listing_id}")
async def update_listing(
    listing_id:   str,
    payload:      ListingUpdate,
    current_user: User         = Depends(get_current_user),
    db:           AsyncSession = Depends(get_db),
):
    result  = await db.execute(
        select(Listing)
        .options(selectinload(Listing.seller), selectinload(Listing.category))
        .where(Listing.id == listing_id)
    )
    listing = result.scalar_one_or_none()
    if not listing:
        raise HTTPException(404, "Listing not found")
    if listing.seller_id != current_user.id and current_user.role != "admin":
        raise HTTPException(403, "Not your listing")
    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(listing, field, value)
    await db.commit()
    await db.refresh(listing)
    return _listing_dict(listing, DEFAULT_LAT, DEFAULT_LNG)


@router.delete("/{listing_id}")
async def delete_listing(
    listing_id:   str,
    current_user: User         = Depends(get_current_user),
    db:           AsyncSession = Depends(get_db),
):
    result  = await db.execute(select(Listing).where(Listing.id == listing_id))
    listing = result.scalar_one_or_none()
    if not listing:
        raise HTTPException(404, "Listing not found")
    if listing.seller_id != current_user.id and current_user.role != "admin":
        raise HTTPException(403, "Not your listing")
    await db.delete(listing)
    await db.commit()
    return {"message": "Deleted"}


# ─────────────────────────────────────────────────────────────
# POST /api/listings/{id}/images
# Multi-image upload — up to 6 images per listing
# ─────────────────────────────────────────────────────────────
@router.post("/{listing_id}/images")
async def upload_images(
    listing_id:   str,
    images:       List[UploadFile] = File(...),
    current_user: User             = Depends(get_current_user),
    db:           AsyncSession     = Depends(get_db),
):
    """
    Upload multiple product images.

    Storage structure:
      uploads/products/<listing_id>/<uuid>.jpg

    DB update:
      listings.image_urls = "url1,url2,url3"  (comma-separated TEXT)
      → Returned as list via listing.image_url_list property

    Max: 6 images per listing.
    Allowed types: JPEG, PNG, WebP.
    Max size: 5MB per image.
    """
    result  = await db.execute(select(Listing).where(Listing.id == listing_id))
    listing = result.scalar_one_or_none()
    if not listing:
        raise HTTPException(404, "Listing not found")
    if listing.seller_id != current_user.id and current_user.role != "admin":
        raise HTTPException(403, "Not your listing")

    # Create folder: uploads/products/<listing_id>/
    folder = os.path.join(UPLOAD_DIR, listing_id)
    os.makedirs(folder, exist_ok=True)

    existing_urls = listing.image_url_list
    new_urls      = []
    errors        = []

    for file in images[:6]:  # max 6
        # Validate type
        if file.content_type not in ALLOWED_TYPES:
            errors.append(f"{file.filename}: unsupported type {file.content_type}")
            continue

        # Read and validate size
        content = await file.read()
        if len(content) > MAX_SIZE_MB * 1024 * 1024:
            errors.append(f"{file.filename}: too large (max {MAX_SIZE_MB}MB)")
            continue

        # Generate unique filename
        ext      = os.path.splitext(file.filename or "img")[-1].lower() or ".jpg"
        filename = f"{uuid.uuid4().hex}{ext}"
        filepath = os.path.join(folder, filename)

        with open(filepath, "wb") as f:
            f.write(content)

        # Build URL that FastAPI can serve via /uploads static mount
        url = f"/uploads/products/{listing_id}/{filename}"
        new_urls.append(url)

    # Cap total at 6 images
    all_urls = (existing_urls + new_urls)[:6]
    listing.image_urls = ",".join(all_urls)

    await db.commit()

    resp = {"image_urls": all_urls, "count": len(all_urls)}
    if errors:
        resp["errors"] = errors
    return resp
