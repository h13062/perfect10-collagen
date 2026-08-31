"""Customer CRUD endpoints. All require an authenticated user."""
from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query, Response, status

from app.deps import get_current_user
from app.repositories.memory import MockDB, get_db
from app.schemas import CustomerCreate, CustomerPublic, CustomerUpdate, ProfilePublic
from app.services import customer_service

router = APIRouter(
    prefix="/customers",
    tags=["customers"],
    dependencies=[Depends(get_current_user)],
)


@router.get("", response_model=list[CustomerPublic])
def list_customers(
    db: MockDB = Depends(get_db),
    assigned_rep_id: Optional[str] = Query(default=None),
    include_inactive: bool = Query(default=False),
    search: Optional[str] = Query(default=None),
) -> list[dict]:
    return customer_service.list_customers(
        db,
        assigned_rep_id=assigned_rep_id,
        include_inactive=include_inactive,
        search=search,
    )


@router.post("", response_model=CustomerPublic, status_code=status.HTTP_201_CREATED)
def create_customer(payload: CustomerCreate, db: MockDB = Depends(get_db)) -> dict:
    return customer_service.create_customer(db, payload)


@router.get("/{customer_id}", response_model=CustomerPublic)
def get_customer(customer_id: str, db: MockDB = Depends(get_db)) -> dict:
    return customer_service.get_customer(db, customer_id)


@router.patch("/{customer_id}", response_model=CustomerPublic)
def update_customer(
    customer_id: str, payload: CustomerUpdate, db: MockDB = Depends(get_db)
) -> dict:
    return customer_service.update_customer(db, customer_id, payload)


@router.delete("/{customer_id}", status_code=status.HTTP_204_NO_CONTENT)
def deactivate_customer(customer_id: str, db: MockDB = Depends(get_db)) -> Response:
    customer_service.deactivate_customer(db, customer_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
