import httpx
import time

BASE_URL = "http://localhost:8000/api"

def create_seller_and_listings():
    client = httpx.Client()
    
    # 1. Send OTP
    print("Sending OTP...")
    email = "test_seller@example.com"
    res = client.post(f"{BASE_URL}/auth/email-otp/send", json={"email": email})
    data = res.json()
    otp = data.get("dev_otp")
    print(f"OTP: {otp}")

    if not otp:
        print("Could not get dev_otp, maybe Dev mode is off?")
        return

    # 2. Verify OTP
    print("Verifying OTP...")
    res = client.post(f"{BASE_URL}/auth/email-otp/verify", json={"email": email, "otp": otp})
    verify_token = res.json().get("token")
    print(f"Verify Token: {verify_token}")

    # 3. Register Seller
    print("Registering seller...")
    reg_data = {
        "role": "seller",
        "name": "Test Seller",
        "email": email,
        "phone": "9999999999",
        "password": "password123",
        "enterprise_name": "Test Enterprise",
        "enterprise_address": "Test Address",
        "material_types": ["cement", "steel"],
        "verify_token": verify_token
    }
    res = client.post(f"{BASE_URL}/auth/register", json=reg_data)
    if res.status_code == 409:
        print("Seller already exists. Trying to login.")
        res = client.post(f"{BASE_URL}/auth/login", data={"username": email, "password": "password123"})
    elif res.status_code != 201:
        print(f"Failed to register: {res.text}")
        return
        
    access_token = res.json().get("access_token")
    print(f"Access Token: {access_token}")

    # 4. Add Listings
    headers = {"Authorization": f"Bearer {access_token}"}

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
        res = client.post(f"{BASE_URL}/listings", json=listing, headers=headers)
        if res.status_code == 200 or res.status_code == 201:
            print(f"Added listing: {listing['name']}")
        else:
            print(f"Failed to add listing {listing['name']}: {res.text}")

if __name__ == '__main__':
    create_seller_and_listings()
