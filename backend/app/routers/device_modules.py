from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user, require_admin
from app.models.device import Device
from app.models.user import User
from app.models.device_module import DeviceModule
from app.schemas.device_module import (
    DeviceModuleCreate,
    DeviceModuleUpdate,
    DeviceModuleResponse,
)

router = APIRouter(
    prefix="/device-modules", 
    tags=["device-modules"],
    dependencies=[Depends(get_current_user)] # auth required for every thing in this router    
)


@router.get("", response_model=List[DeviceModuleResponse])
def list_modules(
    device_id: Optional[int] = Query(None, description="Filter by device"),
    db: Session = Depends(get_db),
):
    query = db.query(DeviceModule).filter(DeviceModule.is_deleted == False)
    if device_id is not None:
        query = query.filter(DeviceModule.device_id == device_id)
    return query.all()


@router.get("/{module_id}", response_model=DeviceModuleResponse)
def get_module(module_id: int, db: Session = Depends(get_db)):
    module = db.query(DeviceModule).filter(
        DeviceModule.id == module_id,
        DeviceModule.is_deleted == False,
    ).first()
    if not module:
        raise HTTPException(status_code=404, detail="Module not found")
    return module


@router.post("", response_model=DeviceModuleResponse, status_code=status.HTTP_201_CREATED)
def create_module(
    payload: DeviceModuleCreate, 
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

    module = DeviceModule(**payload.model_dump())
    db.add(module)
    db.commit()
    db.refresh(module)
    return module


@router.put("/{module_id}", response_model=DeviceModuleResponse)
def update_module(
    module_id: int,
    payload: DeviceModuleUpdate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin) # admin-only
):
    module = db.query(DeviceModule).filter(
        DeviceModule.id == module_id,
        DeviceModule.is_deleted == False,
    ).first()
    if not module:
        raise HTTPException(status_code=404, detail="Module not found")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(module, field, value)

    db.commit()
    db.refresh(module)
    return module


@router.delete("/{module_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_module(
    module_id: int, 
    db: Session = Depends(get_db), 
    _admin: User = Depends(require_admin)
):
    module = db.query(DeviceModule).filter(
        DeviceModule.id == module_id,
        DeviceModule.is_deleted == False,
    ).first()
    if not module:
        raise HTTPException(status_code=404, detail="Module not found")
    module.is_deleted = True
    db.commit()
    return None