import asyncio
from database import users_collection

async def check_users():
    users = []
    async for user in users_collection.find():
        users.append(user)
    print(f"Total Users Found: {len(users)}")
    for u in users:
        print(f"User: {u['username']}, Role: {u['role']}, Hash: {u['hashed_password'][:10]}...")

if __name__ == "__main__":
    asyncio.run(check_users())
