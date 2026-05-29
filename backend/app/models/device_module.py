from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class DeviceModule(Base):
    __tablename__ = "device_modules"

    id = Column(Integer, primary_key=True, autoincrement=True)
    device_id = Column(Integer, ForeignKey("devices.id"), nullable=False, index=True)

    slot_number = Column(Integer, nullable=False)
    module_type = Column(String(100), nullable=False)   # e.g., 'PAC 4DI/2DO', 'PAC RS485'
    serial_number = Column(String(100))
    firmware_version = Column(String(50))
    installed_at = Column(DateTime, server_default=func.now())
    notes = Column(String(255))

    is_deleted = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    device = relationship("Device", back_populates="modules")