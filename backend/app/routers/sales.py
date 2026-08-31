"""Sales endpoints. All require an authenticated user."""
from __future__ import annotations

from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, Query, Response, status

from app.deps import get_current_user
from app.repositories.memory import MockDB, get_db
from app.schemas import ProfilePublic, SaleCreate, SaleDetail, SalePublic, SaleUpdate
from app.services import sales_service

router = APIRouter(prefix="/sales", tags=["sales"])


@router.get("", response_model=list[SaleDetail])
def list_sales(
    db: MockDB = Depends(get_db),
    _user: ProfilePublic = Depends(get_current_user),
    rep_id: Optional[str] = Query(default=None),
    customer_id: Optional[str] = Query(default=None),
    product_id: Optional[str] = Query(default=None),
    date_from: Optional[date] = Query(default=None),
    date_to: Optional[date] = Query(default=None),
) -> list[dict]:
    rows = sales_service.list_sales(
        db,
        rep_id=rep_id,
        customer_id=customer_id,
        product_id=product_id,
        date_from=date_from,
        date_to=date_to,
    )
    return [sales_service.to_detail(db, r) for r in rows]


@router.post("", response_model=SaleDetail, status_code=status.HTTP_201_CREATED)
def log_sale(
    payload: SaleCreate,
    db: MockDB = Depends(get_db),
    user: ProfilePublic = Depends(get_current_user),
) -> dict:
    sale = sales_service.log_sale(db, payload, user)
    return sales_service.to_detail(db, sale)


@router.get("/{sale_id}", response_model=SalePublic)
def get_sale(
    sale_id: str,
    db: MockDB = Depends(get_db),
    _user: ProfilePublic = Depends(get_current_user),
) -> dict:
    return sales_service.to_public(db, sales_service.get_sale(db, sale_id))


@router.patch("/{sale_id}", response_model=SaleDetail)
def update_sale(
    sale_id: str,
    payload: SaleUpdate,
    db: MockDB = Depends(get_db),
    _user: ProfilePublic = Depends(get_current_user),
) -> dict:
    return sales_service.to_detail(db, sales_service.update_sale(db, sale_id, payload))


@router.delete("/{sale_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_sale(
    sale_id: str,
    db: MockDB = Depends(get_db),
    _user: ProfilePublic = Depends(get_current_user),
) -> Response:
    sales_service.delete_sale(db, sale_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
