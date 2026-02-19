import motor.motor_asyncio
from datetime import datetime
from bson import ObjectId

MONGO_DETAILS = "mongodb://localhost:27017"

client = motor.motor_asyncio.AsyncIOMotorClient(MONGO_DETAILS)

database = client.vehicle_pass_system

vehicle_collection = database.get_collection("vehicles")
access_logs_collection = database.get_collection("access_logs")
users_collection = database.get_collection("users")

# Helpers

def vehicle_helper(vehicle) -> dict:
    return {
        "id": str(vehicle["_id"]),
        "status": vehicle["status"],
        "location_status": vehicle.get("location_status", "OUTSIDE"), # Default to OUTSIDE
        "owner": vehicle["owner"],
        "vehicle": vehicle["vehicle"],
    }

def log_helper(log) -> dict:
    return {
        "id": str(log["_id"]),
        "timestamp": log["timestamp"],
        "plate": log["plate"],
        "action": log["action"],
        "status": log["status"],
        "guard_username": log.get("guard_username", "System"),
        "location": log.get("location", "")
    }

def user_helper(user) -> dict:
    return {
        "username": user["username"],
        "role": user["role"],
        "hashed_password": user["hashed_password"],
        "full_name": user.get("full_name", ""),
        "contact_number": user.get("contact_number", "")
    }

# CRUD Operations

async def retrieve_vehicle(plate_number: str):
    vehicle = await vehicle_collection.find_one({"vehicle.plate_number": plate_number})
    if vehicle:
        return vehicle_helper(vehicle)
    return None

async def add_access_log(log_data: dict):
    log = await access_logs_collection.insert_one(log_data)
    new_log = await access_logs_collection.find_one({"_id": log.inserted_id})
    return log_helper(new_log)

async def retrieve_logs(limit: int = 20):
    logs = []
    cursor = access_logs_collection.find().sort("timestamp", -1).limit(limit)
    async for log in cursor:
        logs.append(log_helper(log))
    return logs

async def update_vehicle_location_status(plate_number: str, location: str):
    await vehicle_collection.update_one(
        {"vehicle.plate_number": plate_number},
        {"$set": {"location_status": location}}
    )

async def retrieve_all_vehicles():
    vehicles = []
    async for vehicle in vehicle_collection.find():
        vehicles.append(vehicle_helper(vehicle))
    return vehicles

async def get_user(username: str):
    user = await users_collection.find_one({"username": username})
    if user:
        return user_helper(user)
    return None

async def create_user(user_data: dict):
    user = await users_collection.insert_one(user_data)
    return user

async def retrieve_all_users():
    users = []
    async for user in users_collection.find():
        users.append(user_helper(user))
    return users
