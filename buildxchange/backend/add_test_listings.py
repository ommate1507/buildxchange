import asyncio
import uuid
import random
from sqlalchemy import select
from core.database import SessionLocal, engine, Base
from models.user import User
from models.category import Category
from models.listing import Listing
from core.security import hash_password

async def populate():
    async with SessionLocal() as db:
        # 1. Ensure we have a seller
        res = await db.execute(select(User).where(User.role == 'seller'))
        seller = res.scalars().first()
        
        if not seller:
            print("Creating a demo seller...")
            seller = User(
                id=str(uuid.uuid4()),
                name="Demo Seller",
                email="seller@example.com",
                phone="9876543210",
                password_hash=hash_password("Demo@1234"),
                role="seller",
                enterprise_name="BuildX Demo Corp",
                enterprise_address="Pune, Maharashtra",
                is_verified=True
            )
            db.add(seller)
            await db.commit()
            await db.refresh(seller)

        # 2. Get categories
        res = await db.execute(select(Category))
        categories = res.scalars().all()
        if not categories:
            print("No categories found. Run populate_cats.py first.")
            return

        # 3. Add some listings
        test_listings = [
            {
                "name": "UltraTech Cement - OPC 53 Grade",
                "cat": "Cement",
                "price": 380,
                "market": 420,
                "unit": "bag",
                "qty": 500,
                "cond": "new"
            },
            {
                "name": "TATA Tiscon SD Rebar 12mm",
                "cat": "Steel & Rebar",
                "price": 65,
                "market": 72,
                "unit": "kg",
                "qty": 2000,
                "cond": "new"
            },
            {
                "name": "Red Bricks - Premium Quality",
                "cat": "Bricks & Blocks",
                "price": 7.5,
                "market": 9,
                "unit": "piece",
                "qty": 10000,
                "cond": "new"
            },
            {
                "name": "Surplus River Sand (Crushed)",
                "cat": "Sand & Aggregates",
                "price": 1200,
                "market": 1600,
                "unit": "ton",
                "qty": 15,
                "cond": "surplus"
            },
            {
                "name": "Leftover Ceramic Tiles (White)",
                "cat": "Tiles & Flooring",
                "price": 25,
                "market": 45,
                "unit": "sqft",
                "qty": 450,
                "cond": "surplus"
            },
            {
                "name": "Finolex Electrical Wire 1.5sqmm",
                "cat": "Electrical",
                "price": 1100,
                "market": 1400,
                "unit": "coil",
                "qty": 20,
                "cond": "new"
            }
        ]

        print(f"Adding {len(test_listings)} listings...")
        for item in test_listings:
            # Find category
            cat = next((c for c in categories if c.name == item["cat"]), categories[0])
            
            listing = Listing(
                id=str(uuid.uuid4()),
                seller_id=seller.id,
                category_id=cat.id,
                name=item["name"],
                description=f"High quality {item['name']} for construction projects.",
                brand=item["name"].split(' ')[0],
                condition=item["cond"],
                condition_detail="Excellent" if item["cond"] == "new" else "Unused Surplus",
                price=item["price"],
                market_price=item["market"],
                unit=item["unit"],
                quantity=item["qty"],
                lat=18.5204 + (random.random() - 0.5) * 0.1, # Near Pune
                lng=73.8567 + (random.random() - 0.5) * 0.1,
                is_active=True
            )
            db.add(listing)
        
        await db.commit()
        print("Test listings added successfully!")

if __name__ == "__main__":
    asyncio.run(populate())
