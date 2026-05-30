from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user, require_admin
from app.models.device import Device
from app.models.user import User
from app.models.device_interface import DeviceInterface
from app.schemas.device_interface import (
    DeviceInterfaceCreate,
    DeviceInterfaceUpdate,
    DeviceInterfaceResponse,
)

router = APIRouter(
    prefix="/device-interfaces", 
    tags=["device-interfaces"],
    dependencies=[Depends(get_current_user)] # auth required for every thing in this router    
)


@router.get("", response_model=List[DeviceInterfaceResponse])
def list_interfaces(
    device_id: Optional[int] = Query(None, description="Filter by device"),
    db: Session = Depends(get_db),
):
    query = db.query(DeviceInterface).filter(DeviceInterface.is_deleted == False)
    if device_id is not None:
        query = query.filter(DeviceInterface.device_id == device_id)
    return query.all()


@router.get("/{interface_id}", response_model=DeviceInterfaceResponse)
def get_interface(interface_id: int, db: Session = Depends(get_db)):
    iface = db.query(DeviceInterface).filter(
        DeviceInterface.id == interface_id,
        DeviceInterface.is_deleted == False,
    ).first()
    if not iface:
        raise HTTPException(status_code=404, detail="Interface not found")
    return iface


@router.post("", response_model=DeviceInterfaceResponse, status_code=status.HTTP_201_CREATED)
def create_interface(
    payload: DeviceInterfaceCreate, 
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin) # admin-only
):
    device = db.query(Device).filter(
        Device.id == payload.device_id,
        Device.is_deleted == False,
    ).first()
    if not device:
        raise HTTPException(
            status_code=400,
            detail=f"Device {payload.device_id} does not exist or has been deleted",
        )

    iface = DeviceInterface(**payload.model_dump())
    db.add(iface)
    db.commit()
    db.refresh(iface)
    return iface


@router.put("/{interface_id}", response_model=DeviceInterfaceResponse)
def update_interface(
    interface_id: int,
    payload: DeviceInterfaceUpdate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin) # admin-only
):
    iface = db.query(DeviceInterface).filter(
        DeviceInterface.id == interface_id,
        DeviceInterface.is_deleted == False,
    ).first()
    if not iface:
        raise HTTPException(status_code=404, detail="Interface not found")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(iface, field, value)

    db.commit()
    db.refresh(iface)
    return iface


@router.delete("/{interface_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_interface(
    interface_id: int, 
    db: Session = Depends(get_db), 
    _admin: User = Depends(require_admin)
):
    iface = db.query(DeviceInterface).filter(
        DeviceInterface.id == interface_id,
        DeviceInterface.is_deleted == False,
    ).first()
    if not iface:
        raise HTTPException(status_code=404, detail="Interface not found")
    iface.is_deleted = True
    db.commit()
    return None