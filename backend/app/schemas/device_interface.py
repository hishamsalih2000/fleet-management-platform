from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict


class DeviceInterfaceBase(BaseModel):
    port_name: str
    interface_type: Optional[str] = None
    measurement_type: Optional[str] = None
    is_active: bool = True
    notes: Optional[str] = None


class DeviceInterfaceCreate(DeviceInterfaceBase):
    device_id: int


class DeviceInterfaceUpdate(BaseModel):
    port_name: Optional[str] = None
    interface_type: Optional[str] = None
    measurement_type: Optional[str] = None
    is_active: Optional[bool] = None
    notes: Optional[str] = None


class DeviceInterfaceResponse(DeviceInterfaceBase):
    id: int
    device_id: int
    is_deleted: bool
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)