import asyncio
from database import vehicle_collection

async def main():
    try:
        count = await vehicle_collection.count_documents({})
        print(f"Vehicle count: {count}")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    asyncio.run(main())
