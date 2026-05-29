from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class Device(Base):
    __tablename__ = "devices"

    id = Column(Integer, primary_key=True, autoincrement=True)
    device_type_id = Column(Integer, ForeignKey("device_types.id"), nullable=False, index=True)
    location_id = Column(Integer, ForeignKey("locations.id"), nullable=False, index=True)

    # Identity
    serial_number = Column(String(100), unique=True, nullable=False, index=True)
    mac_address = Column(String(17), unique=True, index=True)

    # Network configuration
    ip_address = Column(String(45))   # IPv6 fits in 45 chars
    subnet_mask = Column(String(45))
    gateway = Column(String(45))

    # RS-485 configuration
    modbus_slave_id = Column(Integer)
    baud_rate = Column(Integer)

    # State
    firmware_version = Column(String(50))
    hardware_write_protected = Column(Boolean, default=False, nullable=False)
    health_status = Column(String(50), default="unknown", nullable=False)
    last_seen_at = Column(DateTime, nullable=True)

    # Installation metadata
    installation_date = Column(DateTime)
    notes = Column(String(500))

    # Audit
    is_deleted = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    # Relationships
    device_type = relationship("DeviceType", back_populates="devices")
    location = relationship("Location", back_populates="devices")
    interfaces = relationship("DeviceInterface", back_populates="device")
    modules = relationship("DeviceModule", back_populates="device")