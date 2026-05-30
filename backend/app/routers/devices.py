from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.dependencies import get_current_user, require_admin
from app.models.device import Device
from app.models.user import User
from app.models.device_type import DeviceType
from app.models.location import Location
from app.schemas.device import DeviceCreate, DeviceUpdate, DeviceResponse

router = APIRouter(
    prefix="/devices", 
    tags=["devices"],
    dependencies=[Depends(get_current_user)] # auth required for every thing in this router    
)


@router.get("", response_model=List[DeviceResponse])
def list_devices(
    customer_id: Optional[int] = Query(None, description="Filter by customer (joins through locations)"),
    location_id: Optional[int] = Query(None, description="Filter by location"),
    device_type_id: Optional[int] = Query(None, description="Filter by device model"),
    health_status: Optional[str] = Query(None, description="Filter by health status"),
    db: Session = Depends(get_db),
):
    query = (
        db.query(Device)
        .options(
            joinedload(Device.device_type),
            joinedload(Device.location),
        )
        .filter(Device.is_deleted == False)
    )

    if customer_id is not None:
        query = query.join(Location).filter(Location.customer_id == customer_id)
    if location_id is not None:
        query = query.filter(Device.location_id == location_id)
    if device_type_id is not None:
        query = query.filter(Device.device_type_id == device_type_id)
    if health_status:
        query = query.filter(Device.health_status == health_status)

    return query.all()


@router.get("/{device_id}", response_model=DeviceResponse)
def get_device(device_id: int, db: Session = Depends(get_db)):
    device = (
        db.query(Device)
        .options(
            joinedload(Device.device_type),
            joinedload(Device.location),
        )
        .filter(Device.id == device_id, Device.is_deleted == False)
        .first()
    )
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")
    return device


@router.post("", response_model=DeviceResponse, status_code=status.HTTP_201_CREATED)
def create_device(
    payload: DeviceCreate, 
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin) # admin-only
):
    # Validate device_type exists and is active
    device_type = db.query(DeviceType).filter(
        DeviceType.id == payload.device_type_id,
        DeviceType.is_deleted == False,
    ).first()
    if not device_type:
        raise HTTPException(
            status_code=400,
            detail=f"Device type {payload.device_type_id} does not exist or has been deleted",
        )

    # Validate location exists and is active
    location = db.query(Location).filter(
        Location.id == payload.location_id,
        Location.is_deleted == False,
    ).first()
    if not location:
        raise HTTPException(
            status_code=400,
            detail=f"Location {payload.location_id} does not exist or has been deleted",
        )

    # Check serial number uniqueness explicitly for a clean error
    existing = db.query(Device).filter(Device.serial_number == payload.serial_number).first()
    if existing:
        raise HTTPException(
            status_code=409,
            detail=f"Serial number {payload.serial_number} already exists",
        )
    # Check mac address uniqueness if provided
    if payload.mac_address:
        existing = db.query(Device).filter(Device.mac_address == payload.mac_address).first()
        if existing:
            raise HTTPException(
                status_code=409,
                detail=f"MAC address {payload.mac_address} already exists",
            )

    device = Device(**payload.model_dump())
    db.add(device)
    db.commit()

    # Re-fetch with relationships loaded so the nested response works
    db.refresh(device)
    db.query(Device).options(
        joinedload(Device.device_type),
        joinedload(Device.location),
    ).filter(Device.id == device.id).first()
    return device


@router.put("/{device_id}", response_model=DeviceResponse)
def update_device(
    device_id: int,
    payload: DeviceUpdate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin) # admin-only
):
    device = db.query(Device).filter(
        Device.id == device_id,
        Device.is_deleted == False,
    ).first()
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")

    # If location is changing, validate the new one
    if payload.location_id is not None and payload.location_id != device.location_id:
        new_location = db.query(Location).filter(
            Location.id == payload.location_id,
            Location.is_deleted == False,
        ).first()
        if not new_location:
            raise HTTPException(
                status_code=400,
                detail=f"Location {payload.location_id} does not exist or has been deleted",
            )

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(device, field, value)

    db.commit()
    db.refresh(device)
    return device


@router.delete("/{device_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_device(
    device_id: int, 
    db: Session = Depends(get_db), 
    _admin: User = Depends(require_admin)
):
    device = db.query(Device).filter(
        Device.id == device_id,
        Device.is_deleted == False,
    ).first()
    if not device:
        raise HTTPException(status_code=404, detail="Device not found")
    device.is_deleted = True
    db.commit()
    return None