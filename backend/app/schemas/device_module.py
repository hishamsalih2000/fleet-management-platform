from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict


class DeviceModuleBase(BaseModel):
    slot_number: int
    module_type: str
    serial_number: Optional[str] = None
    firmware_version: Optional[str] = None
    installed_at: Optional[datetime] = None
    notes: Optional[str] = None


class DeviceModuleCreate(DeviceModuleBase):
    device_id: int


class DeviceModuleUpdate(BaseModel):
    slot_number: Optional[int] = None
    module_type: Optional[str] = None
    serial_number: Optional[str] = None
    firmware_version: Optional[str] = None
    installed_at: Optional[datetime] = None
    notes: Optional[str] = None


class DeviceModuleResponse(DeviceModuleBase):
    id: int
    device_id: int
    is_deleted: bool
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)