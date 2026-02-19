import asyncio
from database import users_collection, create_user, get_user
from auth import get_password_hash

async def seed_users():
    # Admin
    admin = await get_user("admin")
    if not admin:
        print("Creating admin user...")
        await create_user({
            "username": "admin",
            "hashed_password": get_password_hash("admin123"),
            "role": "admin"
        })
    else:
        print("Admin user already exists.")

    # Guard
    guard = await get_user("guard")
    if not guard:
        print("Creating guard user...")
        await create_user({
            "username": "guard",
            "hashed_password": get_password_hash("guard123"),
            "role": "guard"
        })
    else:
        print("Guard user already exists.")

if __name__ == "__main__":
    asyncio.run(seed_users())
