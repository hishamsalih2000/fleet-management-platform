from datetime import date, datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict


class ServiceBase(BaseModel):
    service_type: str
    description: Optional[str] = None
    start_date: date
    end_date: Optional[date] = None
    is_active: bool = True


class ServiceCreate(ServiceBase):
    customer_id: int


class ServiceUpdate(BaseModel):
    service_type: Optional[str] = None
    description: Optional[str] = None
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    is_active: Optional[bool] = None


class ServiceResponse(ServiceBase):
    id: int
    customer_id: int
    is_deleted: bool
    created_at: datetime
    updated_at: datetime
    model_config = ConfigDict(from_attributes=True)