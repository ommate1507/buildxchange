import asyncio
import os
import glob
import shutil
from sqlalchemy import select, update
from core.database import SessionLocal
from models.listing import Listing

# Paths
SRC_DIR = r"C:\Users\omraj\.gemini\antigravity\brain\1ee6f3e2-5d7f-4625-ab62-839cf297f571"
DEST_DIR = r"d:\Download\buildxchange_fixed1\buildxchange\backend\uploads"

# Mapping material names to image prefixes
MAPPING = {
    "UltraTech Cement": "cement_bags_ultratech",
    "TATA Tiscon": "steel_rebars_tata",
    "Red Bricks": "red_bricks_stack",
    "Surplus River Sand": "river_sand_pile_realistic",
    "Leftover Ceramic Tiles": "ceramic_tiles_white_realistic",
    "Finolex Electrical Wire": "electrical_wire_coils_finolex_realistic"
}

# New filenames
FILENAMES = {
    "UltraTech Cement": "cement.png",
    "TATA Tiscon": "steel.png",
    "Red Bricks": "bricks.png",
    "Surplus River Sand": "sand.png",
    "Leftover Ceramic Tiles": "tiles.png",
    "Finolex Electrical Wire": "wire.png"
}

async def update_images():
    # 1. Copy images
    if not os.path.exists(DEST_DIR):
        os.makedirs(DEST_DIR)

    for material, prefix in MAPPING.items():
        pattern = os.path.join(SRC_DIR, f"{prefix}_*.png")
        files = glob.glob(pattern)
        if files:
            src = files[0]
            dest = os.path.join(DEST_DIR, FILENAMES[material])
            shutil.copy(src, dest)
            print(f"Copied {src} to {dest}")

    # 2. Update database
    async with SessionLocal() as db:
        res = await db.execute(select(Listing))
        listings = res.scalars().all()
        
        for l in listings:
            for material, filename in FILENAMES.items():
                if material in l.name:
                    # Update image_urls (using relative path that FastAPI serves via StaticFiles)
                    # Assuming StaticFiles is mounted at /uploads
                    url = f"http://localhost:8000/uploads/{filename}"
                    l.image_urls = url
                    print(f"Updated listing '{l.name}' with image {url}")
        
        await db.commit()
        print("Database updated with real image URLs.")

if __name__ == "__main__":
    asyncio.run(update_images())
