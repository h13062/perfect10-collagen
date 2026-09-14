"""Product / inventory CRUD endpoints.

Read (list / low-stock / get) is available to any authenticated user - a rep
needs to see stock on hand to log a sale. Create / update / restock /
deactivate are **admin only**: inventory is managed centrally, not per-rep.

Route ordering note: the static ``/low-stock`` path is declared before the
parameterized ``/{identifier}`` path so it is never swallowed as an id/SKU.
"""
from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Query, Response, status

from app.deps import get_current_user, require_admin
from app.repositories.memory import MockDB, get_db
from app.schemas import ProductCreate, ProductPublic, ProductRestock, ProductUpdate
from app.services import product_service

router = APIRouter(
    prefix="/products",
    tags=["products"],
    dependencies=[Depends(get_current_user)],
)


@router.get("", response_model=list[ProductPublic])
def list_products(
    db: MockDB = Depends(get_db),
    include_inactive: bool = Query(default=False),
    low_stock: bool = Query(default=False),
    search: Optional[str] = Query(default=None),
) -> list[dict]:
    rows = product_service.list_products(
        db,
        include_inactive=include_inactive,
        low_stock_only=low_stock,
        search=search,
    )
    return [product_service.to_public(r) for r in rows]


@router.get("/low-stock", response_model=list[ProductPublic])
def list_low_stock(db: MockDB = Depends(get_db)) -> list[dict]:
    return [product_service.to_public(r) for r in product_service.list_low_stock(db)]


@router.post(
    "",
    response_model=ProductPublic,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_admin)],
)
def create_product(payload: ProductCreate, db: MockDB = Depends(get_db)) -> dict:
    return product_service.to_public(product_service.create_product(db, payload))


@router.get("/{identifier}", response_model=ProductPublic)
def get_product(identifier: str, db: MockDB = Depends(get_db)) -> dict:
    return product_service.to_public(product_service.get_product(db, identifier))


@router.patch(
    "/{product_id}",
    response_model=ProductPublic,
    dependencies=[Depends(require_admin)],
)
def update_product(
    product_id: str, payload: ProductUpdate, db: MockDB = Depends(get_db)
) -> dict:
    return product_service.to_public(product_service.update_product(db, product_id, payload))


@router.post(
    "/{product_id}/restock",
    response_model=ProductPublic,
    dependencies=[Depends(require_admin)],
)
def restock_product(
    product_id: str, payload: ProductRestock, db: MockDB = Depends(get_db)
) -> dict:
    return product_service.to_public(
        product_service.restock_product(db, product_id, payload.quantity)
    )


@router.delete(
    "/{product_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_admin)],
)
def deactivate_product(product_id: str, db: MockDB = Depends(get_db)) -> Response:
    product_service.deactivate_product(db, product_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
