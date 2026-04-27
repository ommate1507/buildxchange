import sqlite3
import uuid
import datetime

db_path = "buildxchange.db"

def add_data():
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    seller_id = str(uuid.uuid4())
    now = datetime.datetime.now(datetime.timezone.utc).isoformat()
    
    # Insert seller
    cursor.execute("""
        INSERT INTO users (id, name, email, phone, password_hash, role, enterprise_name, enterprise_address, is_verified, is_active, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (seller_id, "Test Seller", "test_seller_db@example.com", "9999999998", "fake_hash", "seller", "Test Shop", "Test Addr", 1, 1, now, now))

    # Insert listings
    listings = [
        {
            "name": "UltraTech OPC 53 Grade Cement",
            "brand": "UltraTech",
            "price": 380.0,
            "unit": "bag",
            "quantity": 100,
            "condition": "new",
            "market_price": 420.0,
            "description": "High quality cement for construction",
        },
        {
            "name": "Tata Tiscon TMT Bar 12mm",
            "brand": "Tata Tiscon",
            "price": 65.0,
            "unit": "kg",
            "quantity": 5000,
            "condition": "new",
            "market_price": 75.0,
            "description": "High strength TMT rebar",
        },
        {
            "name": "Red Bricks (Premium)",
            "brand": "Local",
            "price": 6.5,
            "unit": "piece",
            "quantity": 10000,
            "condition": "new",
            "market_price": 8.0,
            "description": "Kiln-baked premium red bricks",
        }
    ]

    for listing in listings:
        list_id = str(uuid.uuid4())
        cursor.execute("""
            INSERT INTO listings (id, seller_id, name, description, brand, condition, price, market_price, unit, quantity, is_active, created_at, updated_at, condition_detail)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (list_id, seller_id, listing["name"], listing["description"], listing["brand"], listing["condition"], listing["price"], listing["market_price"], listing["unit"], listing["quantity"], 1, now, now, 'new_good'))

    conn.commit()
    conn.close()
    print("Test data inserted successfully.")

if __name__ == "__main__":
    add_data()
