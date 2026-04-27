import asyncio
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from sqlalchemy import select
import uuid

from core.database import Base
from models.category import Category

DATABASE_URL = "sqlite+aiosqlite:///./buildxchange.db"

engine = create_async_engine(DATABASE_URL)
AsyncSessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

async def populate_categories():
    categories = [
        {"name": "Cement", "slug": "cement", "icon": "🧱", "sort_order": 1},
        {"name": "Steel & Rebar", "slug": "steel", "icon": "🏗️", "sort_order": 2},
        {"name": "Sand & Aggregates", "slug": "sand", "icon": "🏜️", "sort_order": 3},
        {"name": "Bricks & Blocks", "slug": "bricks", "icon": "🧱", "sort_order": 4},
        {"name": "Plumbing & Pipes", "slug": "plumbing", "icon": "🚰", "sort_order": 5},
        {"name": "Electrical", "slug": "electrical", "icon": "⚡", "sort_order": 6},
        {"name": "Paint & Finishing", "slug": "paint", "icon": "🎨", "sort_order": 7},
        {"name": "Wood & Timber", "slug": "wood", "icon": "🪵", "sort_order": 8},
        {"name": "Tiles & Flooring", "slug": "tiles", "icon": "🔳", "sort_order": 9},
        {"name": "Tools & Equipment", "slug": "tools", "icon": "🛠️", "sort_order": 10},
    ]

    async with AsyncSessionLocal() as db:
        for cat_data in categories:
            # Check if exists
            result = await db.execute(select(Category).where(Category.slug == cat_data["slug"]))
            if not result.scalar_one_or_none():
                cat = Category(id=str(uuid.uuid4()), **cat_data)
                db.add(cat)
        await db.commit()
    print("Categories populated successfully.")

if __name__ == "__main__":
    asyncio.run(populate_categories())
