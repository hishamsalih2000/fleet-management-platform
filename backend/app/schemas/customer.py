from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr, ConfigDict


class CustomerBase(BaseModel):
    """Fields shared between create and response schemas."""
    company_name: str
    contact_email: Optional[EmailStr] = None
    contact_phone: Optional[str] = None


class CustomerCreate(CustomerBase):
    """What the client sends when creating a customer."""
    pass


class CustomerUpdate(BaseModel):
    """What the client sends when updating — all fields optional for partial updates."""
    company_name: Optional[str] = None
    contact_email: Optional[EmailStr] = None
    contact_phone: Optional[str] = None


class CustomerResponse(CustomerBase):
    """What the server sends back — includes server-managed fields."""
    id: int
    is_deleted: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)