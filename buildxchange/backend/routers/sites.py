from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from core.database     import get_db
from core.dependencies import get_current_user
from models.user       import User
from models.site       import ConstructionSite
from schemas.site      import SiteCreate, SiteUpdate, SiteResponse

router = APIRouter()


# ── GET /api/sites/mine ───────────────────────────────────────────────────────
@router.get("/mine")
async def get_my_sites(
    current_user: User         = Depends(get_current_user),
    db:           AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(ConstructionSite)
        .where(ConstructionSite.owner_id == current_user.id,
               ConstructionSite.is_active == True)
        .order_by(ConstructionSite.created_at.desc())
    )
    sites = result.scalars().all()
    return {"data": [SiteResponse.model_validate(s) for s in sites]}


# ── POST /api/sites ───────────────────────────────────────────────────────────
@router.post("", status_code=201, response_model=SiteResponse)
async def create_site(
    payload:      SiteCreate,
    current_user: User         = Depends(get_current_user),
    db:           AsyncSession = Depends(get_db),
):
    site = ConstructionSite(
        owner_id = current_user.id,
        name     = payload.name,
        address  = payload.address,
        city     = payload.city,
        state    = payload.state,
        pincode  = payload.pincode,
        lat      = payload.lat,
        lng      = payload.lng,
        type     = payload.type or "residential",
    )
    db.add(site)
    await db.commit()
    await db.refresh(site)
    return SiteResponse.model_validate(site)


# ── PUT /api/sites/{id} ───────────────────────────────────────────────────────
@router.put("/{site_id}", response_model=SiteResponse)
async def update_site(
    site_id:      str,
    payload:      SiteUpdate,
    current_user: User         = Depends(get_current_user),
    db:           AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(ConstructionSite)
        .where(ConstructionSite.id == site_id,
               ConstructionSite.owner_id == current_user.id)
    )
    site = result.scalar_one_or_none()
    if not site:
        raise HTTPException(404, "Site not found")

    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(site, field, value)

    await db.commit()
    await db.refresh(site)
    return SiteResponse.model_validate(site)


# ── DELETE /api/sites/{id} ────────────────────────────────────────────────────
@router.delete("/{site_id}")
async def delete_site(
    site_id:      str,
    current_user: User         = Depends(get_current_user),
    db:           AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(ConstructionSite)
        .where(ConstructionSite.id == site_id,
               ConstructionSite.owner_id == current_user.id)
    )
    site = result.scalar_one_or_none()
    if not site:
        raise HTTPException(404, "Site not found")

    # Soft delete
    site.is_active = False
    await db.commit()
    return {"message": "Site deleted"}
