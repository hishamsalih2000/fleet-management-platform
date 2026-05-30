from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user, require_admin
from app.models.device_type import DeviceType
from app.models.user import User
from app.schemas.device_type import (
    DeviceTypeCreate,
    DeviceTypeUpdate,
    DeviceTypeResponse,
)

router = APIRouter(
    prefix="/device-types", 
    tags=["device-types"],
    dependencies=[Depends(get_current_user)] # auth required for every thing in this router    
)


@router.get("", response_model=List[DeviceTypeResponse])
def list_device_types(
    manufacturer: Optional[str] = Query(None, description="Filter by manufacturer"),
    db: Session = Depends(get_db),
):
    query = db.query(DeviceType).filter(DeviceType.is_deleted == False)
    if manufacturer:
        query = query.filter(DeviceType.manufacturer == manufacturer)
    return query.all()


@router.get("/{device_type_id}", response_model=DeviceTypeResponse)
def get_device_type(device_type_id: int, db: Session = Depends(get_db)):
    device_type = db.query(DeviceType).filter(
        DeviceType.id == device_type_id,
        DeviceType.is_deleted == False,
    ).first()
    if not device_type:
        raise HTTPException(status_code=404, detail="Device type not found")
    return device_type


@router.post("", response_model=DeviceTypeResponse, status_code=status.HTTP_201_CREATED)
def create_device_type(
    payload: DeviceTypeCreate, 
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin) # admin-only
):
    device_type = DeviceType(**payload.model_dump())
    db.add(device_type)
    db.commit()
    db.refresh(device_type)
    return device_type


@router.put("/{device_type_id}", response_model=DeviceTypeResponse)
def update_device_type(
    device_type_id: int,
    payload: DeviceTypeUpdate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin) # admin-only
):
    device_type = db.query(DeviceType).filter(
        DeviceType.id == device_type_id,
        DeviceType.is_deleted == False,
    ).first()
    if not device_type:
        raise HTTPException(status_code=404, detail="Device type not found")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(device_type, field, value)

    db.commit()
    db.refresh(device_type)
    return device_type


@router.delete("/{device_type_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_device_type(
    device_type_id: int, 
    db: Session = Depends(get_db), 
    _admin: User = Depends(require_admin)
):
    device_type = db.query(DeviceType).filter(
        DeviceType.id == device_type_id,
        DeviceType.is_deleted == False,
    ).first()
    if not device_type:
        raise HTTPException(status_code=404, detail="Device type not found")
    device_type.is_deleted = True
    db.commit()
    return None