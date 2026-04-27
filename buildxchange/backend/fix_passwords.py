"""
fix_passwords.py
Run this ONCE to fix the passwords for all demo seed users.

Steps:
  1. Open terminal in C:\buildxchange\backend
  2. Run: C:\buildxchange\venv\Scripts\activate
  3. Run: python fix_passwords.py

This sets the password for all @bxdemo.in users to: Demo@1234
"""
import asyncio
import sys
import os

# Add backend to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

async def main():
    try:
        from passlib.context import CryptContext
        from sqlalchemy import text, select
        from core.database import AsyncSessionLocal, create_tables
        import models  # registers all models

        ctx      = CryptContext(schemes=['bcrypt'], deprecated='auto')
        new_hash = ctx.hash('Demo@1234')

        print(f"\nGenerated hash: {new_hash[:30]}...")
        print(f"Password: Demo@1234\n")

        await create_tables()

        async with AsyncSessionLocal() as db:
            # Check how many demo users exist
            result = await db.execute(
                text("SELECT id, name, email, role FROM users WHERE email LIKE '%@bxdemo.in' ORDER BY role, name")
            )
            rows = result.fetchall()

            if not rows:
                print("❌ No demo users found!")
                print("   Run seed_data.sql in pgAdmin first.\n")
                return

            print(f"Found {len(rows)} demo users:")
            for row in rows:
                print(f"  {row.role:20} {row.name:25} {row.email}")

            # Update all passwords
            await db.execute(
                text("UPDATE users SET password_hash = :h, is_verified = TRUE, is_active = TRUE WHERE email LIKE '%@bxdemo.in'"),
                {"h": new_hash}
            )
            await db.commit()

            print(f"\n✅ Updated passwords for {len(rows)} users.")
            print(f"   Login password: Demo@1234\n")
            print("Demo accounts ready to use:")
            print("  http://localhost:5500/pages/login.html\n")

    except ImportError as e:
        print(f"❌ Import error: {e}")
        print("   Make sure venv is activated:\n")
        print("   C:\\buildxchange\\venv\\Scripts\\activate\n")
    except Exception as e:
        print(f"❌ Error: {type(e).__name__}: {e}\n")
        raise


if __name__ == "__main__":
    asyncio.run(main())
