from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

class OwnerModel(BaseModel):
    full_name: str
    mobile: str

class VehicleDetailsModel(BaseModel):
    plate_number: str
    type: str
    color: str

class VehicleModel(BaseModel):
    status: str
    owner: OwnerModel
    vehicle: VehicleDetailsModel

class AccessLogModel(BaseModel):
    timestamp: datetime
    plate: str
    action: str
    status: str
    guard_username: Optional[str] = None
    location: Optional[str] = None

class ResponseModel(BaseModel):
    data: Optional[list]
    message: str
    code: int
