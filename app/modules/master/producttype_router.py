
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database.session import get_db

from app.modules.master.producttype_schema import (
    ProductTypeCreate,
    ProductTypeUpdate,
    ProductTypeResponse,
)

from app.modules.master import producttype_service

from app.modules.users.dependencies import require_roles
from app.modules.users.models import User


router = APIRouter(
    prefix="/api/masters/product-types",
    tags=["Product Type Master"],
)


# CREATE - OWNER ONLY
@router.post(
    "/",
    response_model=ProductTypeResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_product_type(
    data: ProductTypeCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("OWNER")),
):
    return producttype_service.create_product_type(db, data)


# LIST - ALL APPROVED ROLES
@router.get(
    "/",
    response_model=list[ProductTypeResponse],
)
def get_product_types(
    active_only: bool = Query(default=True),
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles("OWNER", "SHOP_ADMIN", "STAFF")
    ),
):
    return producttype_service.get_product_types(
        db,
        active_only=active_only,
    )


# GET BY ID - ALL APPROVED ROLES
@router.get(
    "/{product_type_id}",
    response_model=ProductTypeResponse,
)
def get_product_type(
    product_type_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles("OWNER", "SHOP_ADMIN", "STAFF")
    ),
):
    return producttype_service.get_product_type(
        db,
        product_type_id,
    )


# UPDATE - OWNER ONLY
@router.put(
    "/{product_type_id}",
    response_model=ProductTypeResponse,
)
def update_product_type(
    product_type_id: int,
    data: ProductTypeUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("OWNER")),
):
    return producttype_service.update_product_type(
        db,
        product_type_id,
        data,
    )


# DEACTIVATE - OWNER ONLY
@router.patch(
    "/{product_type_id}/deactivate",
    response_model=ProductTypeResponse,
)
def deactivate_product_type(
    product_type_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("OWNER")),
):
    return producttype_service.deactivate_product_type(
        db,
        product_type_id,
    )
