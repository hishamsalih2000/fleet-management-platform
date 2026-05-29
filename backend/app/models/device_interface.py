from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class DeviceInterface(Base):
    __tablename__ = "device_interfaces"

    id = Column(Integer, primary_key=True, autoincrement=True)
    device_id = Column(Integer, ForeignKey("devices.id"), nullable=False, index=True)

    port_name = Column(String(50), nullable=False)         # 'L1', 'L2', 'L3', 'RS-485', etc.
    interface_type = Column(String(50))                    # 'Analog', 'Digital', 'Serial', 'Ethernet'
    measurement_type = Column(String(50))                  # 'Voltage', 'Current', 'Temperature'
    is_active = Column(Boolean, default=True, nullable=False)
    notes = Column(String(255))

    is_deleted = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    device = relationship("Device", back_populates="interfaces")