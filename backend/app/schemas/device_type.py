from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict


class DeviceTypeBase(BaseModel):
    manufacturer: str
    model: str
    integrated_memory_gb: Optional[float] = None
    max_harmonics: Optional[int] = None
    supports_rcm: bool = False
    supports_temperature: bool = False
    supports_tariffs: bool = False
    has_module_slots: bool = False
    supported_protocols: Optional[List[str]] = None
    supported_interfaces: Optional[List[str]] = None
    export_formats: Optional[List[str]] = None
    default_modbus_port: Optional[int] = 502
    default_http_port: Optional[int] = 80
    notes: Optional[str] = None


class DeviceTypeCreate(DeviceTypeBase):
    pass


class DeviceTypeUpdate(BaseModel):
    manufacturer: Optional[str] = None
    model: Optional[str] = None
    integrated_memory_gb: Optional[float] = None
    max_harmonics: Optional[int] = None
    supports_rcm: Optional[bool] = None
    supports_temperature: Optional[bool] = None
    supports_tariffs: Optional[bool] = None
    has_module_slots: Optional[bool] = None
    supported_protocols: Optional[List[str]] = None
    supported_interfaces: Optional[List[str]] = None
    export_formats: Optional[List[str]] = None
    default_modbus_port: Optional[int] = None
    default_http_port: Optional[int] = None
    notes: Optional[str] = None


class DeviceTypeResponse(DeviceTypeBase):
    id: int
    is_deleted: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)