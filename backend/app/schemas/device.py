from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict


# Brief sub-schemas for nesting in responses
class DeviceTypeBrief(BaseModel):
    id: int
    manufacturer: str
    model: str
    model_config = ConfigDict(from_attributes=True)


class LocationBrief(BaseModel):
    id: int
    name: str
    city: Optional[str] = None
    customer_id: int
    model_config = ConfigDict(from_attributes=True)


class DeviceBase(BaseModel):
    serial_number: str
    mac_address: Optional[str] = None
    ip_address: Optional[str] = None
    subnet_mask: Optional[str] = None
    gateway: Optional[str] = None
    modbus_slave_id: Optional[int] = None
    baud_rate: Optional[int] = None
    firmware_version: Optional[str] = None
    hardware_write_protected: bool = False
    health_status: str = "unknown"
    last_seen_at: Optional[datetime] = None
    installation_date: Optional[datetime] = None
    notes: Optional[str] = None


class DeviceCreate(DeviceBase):
    device_type_id: int
    location_id: int


class DeviceUpdate(BaseModel):
    serial_number: Optional[str] = None
    mac_address: Optional[str] = None
    ip_address: Optional[str] = None
    subnet_mask: Optional[str] = None
    gateway: Optional[str] = None
    modbus_slave_id: Optional[int] = None
    baud_rate: Optional[int] = None
    firmware_version: Optional[str] = None
    hardware_write_protected: Optional[bool] = None
    health_status: Optional[str] = None
    last_seen_at: Optional[datetime] = None
    installation_date: Optional[datetime] = None
    notes: Optional[str] = None
    location_id: Optional[int] = None   # devices can be moved between locations


class DeviceResponse(DeviceBase):
    id: int
    device_type_id: int
    location_id: int
    device_type: DeviceTypeBrief        # nested
    location: LocationBrief             # nested
    is_deleted: bool
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)