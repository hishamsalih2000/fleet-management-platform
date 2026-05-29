from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class Location(Base):
    __tablename__ = "locations"

    id = Column(Integer, primary_key=True, autoincrement=True)
    customer_id = Column(
        Integer,
        ForeignKey("customers.id"),
        nullable=False,
        index=True,
    )
    name = Column(String(100), nullable=False)
    address = Column(String(255))
    city = Column(String(100))
    postal_code = Column(String(20))
    country = Column(String(100))

    is_deleted = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())

    # Relationship to Customer
    customer = relationship("Customer", back_populates="locations")
    # Relationship to Devices
    devices = relationship("Device", back_populates="location")