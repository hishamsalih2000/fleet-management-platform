from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user, require_admin
from app.models.customer import Customer
from app.models.location import Location
from app.models.user import User
from app.schemas.location import LocationCreate, LocationUpdate, LocationResponse

router = APIRouter(
    prefix="/locations", 
    tags=["locations"],
    dependencies=[Depends(get_current_user)] # auth required for every thing in this router    
)


@router.get("", response_model=List[LocationResponse])
def list_locations(
    customer_id: Optional[int] = Query(None, description="Filter by customer"),
    db: Session = Depends(get_db),
):
    query = db.query(Location).filter(Location.is_deleted == False)
    if customer_id is not None:
        query = query.filter(Location.customer_id == customer_id)
    return query.all()


@router.get("/{location_id}", response_model=LocationResponse)
def get_location(location_id: int, db: Session = Depends(get_db)):
    location = db.query(Location).filter(
        Location.id == location_id,
        Location.is_deleted == False,
    ).first()
    if not location:
        raise HTTPException(status_code=404, detail="Location not found")
    return location


@router.post("", response_model=LocationResponse, status_code=status.HTTP_201_CREATED)
def create_location(
    payload: LocationCreate, 
    db: Session = Depends(get_db), 
    _admin: User = Depends(require_admin)
):
    # Validate the parent customer exists and is active
    customer = db.query(Customer).filter(
        Customer.id == payload.customer_id,
        Customer.is_deleted == False,
    ).first()
    if not customer:
        raise HTTPException(
            status_code=400,
            detail=f"Customer {payload.customer_id} does not exist or has been deleted",
        )

    location = Location(**payload.model_dump())
    db.add(location)
    db.commit()
    db.refresh(location)
    return location


@router.put("/{location_id}", response_model=LocationResponse)
def update_location(
    location_id: int,
    payload: LocationUpdate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_admin)
):
    location = db.query(Location).filter(
        Location.id == location_id,
        Location.is_deleted == False,
    ).first()
    if not location:
        raise HTTPException(status_code=404, detail="Location not found")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(location, field, value)

    db.commit()
    db.refresh(location)
    return location


@router.delete("/{location_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_location(
    location_id: int, 
    db: Session = Depends(get_db), 
    _admin: User = Depends(require_admin)
):
    location = db.query(Location).filter(
        Location.id == location_id,
        Location.is_deleted == False,
    ).first()
    if not location:
        raise HTTPException(status_code=404, detail="Location not found")
    location.is_deleted = True
    db.commit()
    return None