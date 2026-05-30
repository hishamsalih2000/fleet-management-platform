from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user, require_admin
from app.models.customer import Customer
from app.models.service import Service
from app.models.user import User
from app.schemas.service import ServiceCreate, ServiceUpdate, ServiceResponse

router = APIRouter(
    prefix="/services", 
    tags=["services"],
    dependencies=[Depends(get_current_user)] # auth required for every thing in this router    
)


@router.get("", response_model=List[ServiceResponse])
def list_services(
    customer_id: Optional[int] = Query(None, description="Filter by customer"),
    active_only: bool = Query(False, description="Return only currently active service contracts"),
    db: Session = Depends(get_db),
):
    query = db.query(Service).filter(Service.is_deleted == False)
    if customer_id is not None:
        query = query.filter(Service.customer_id == customer_id)
    if active_only:
        query = query.filter(Service.is_active == True)
    return query.all()


@router.get("/{service_id}", response_model=ServiceResponse)
def get_service(service_id: int, db: Session = Depends(get_db)):
    svc = db.query(Service).filter(
        Service.id == service_id,
        Service.is_deleted == False,
    ).first()
    if not svc:
        raise HTTPException(status_code=404, detail="Service not found")
    return svc


@router.post("", response_model=ServiceResponse, status_code=status.HTTP_201_CREATED)
def create_service(
    payload: ServiceCreate, 
    db: Session = Depends(get_db), 
    _admin: User = Depends(require_admin)
):
    customer = db.query(Customer).filter(
        Customer.id == payload.customer_id,
        Customer.is_deleted == False,
    ).first()
    if not customer:
        raise HTTPException(
            status_code=400,
            detail=f"Customer {payload.customer_id} does not exist or has been deleted",
        )

    svc = Service(**payload.model_dump())
    db.add(svc)
    db.commit()
    db.refresh(svc)
    return svc


@router.put("/{service_id}", response_model=ServiceResponse)
def update_service(
    service_id: int,
    payload: ServiceUpdate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin)
):
    svc = db.query(Service).filter(
        Service.id == service_id,
        Service.is_deleted == False,
    ).first()
    if not svc:
        raise HTTPException(status_code=404, detail="Service not found")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(svc, field, value)

    db.commit()
    db.refresh(svc)
    return svc


@router.delete("/{service_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_service(
    service_id: int, 
    db: Session = Depends(get_db), 
    _admin: User = Depends(require_admin)
):
    svc = db.query(Service).filter(
        Service.id == service_id,
        Service.is_deleted == False,
    ).first()
    if not svc:
        raise HTTPException(status_code=404, detail="Service not found")
    svc.is_deleted = True
    db.commit()
    return None