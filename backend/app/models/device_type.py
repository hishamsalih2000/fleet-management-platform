from sqlalchemy import Column, Integer, String, Boolean, DateTime, Float, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class DeviceType(Base):
    __tablename__ = "device_types"

    id = Column(Integer, primary_key=True, autoincrement=True)
    manufacturer = Column(String(100), nullable=False, index=True)
    model = Column(String(100), nullable=False)

    # Hardware capabilities
    integrated_memory_gb = Column(Float)
    max_harmonics = Column(Integer)
    supports_rcm = Column(Boolean, default=False, nullable=False)
    supports_temperature = Column(Boolean, default=False, nullable=False)
    supports_tariffs = Column(Boolean, default=False, nullable=False)
    has_module_slots = Column(Boolean, default=False, nullable=False)

    # Communication (stored as JSON arrays of strings)
    supported_protocols = Column(JSON)
    supported_interfaces = Column(JSON)
    export_formats = Column(JSON)

    # Default network ports
    default_modbus_port = Column(Integer, default=502)
    default_http_port = Column(Integer, default=80)

    notes = Column(String(500))

    is_deleted = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    # Relationship to Devices
    devices = relationship("Device", back_populates="device_type")