from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from core.database  import get_db
from models.category import Category

router = APIRouter()


# ── GET /api/categories ───────────────────────────────────────────────────────
@router.get("")
async def get_categories(db: AsyncSession = Depends(get_db)):
    result     = await db.execute(select(Category).order_by(Category.sort_order))
    categories = result.scalars().all()
    return {
        "data": [
            {
                "id":         c.id,
                "name":       c.name,
                "slug":       c.slug,
                "icon":       c.icon,
                "sort_order": c.sort_order,
            }
            for c in categories
        ]
    }
