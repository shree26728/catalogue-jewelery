
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database import get_db

from app.modules.master.subcategory_Schema import (
    SubcategoryCreate,
    SubcategoryUpdate,
    SubcategoryStatusUpdate,
    SubcategoryResponse,
)

from app.modules.master import subcategory_service

from app.modules.users.dependencies import require_roles
from app.modules.users.models import User


router = APIRouter(
    prefix="/api/masters/subcategories",
    tags=["Subcategory Master"],
)


# CREATE SUBCATEGORY - OWNER ONLY
@router.post(
    "/",
    response_model=SubcategoryResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_subcategory(
    data: SubcategoryCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("OWNER")),
):
    return subcategory_service.create_subcategory(db, data)


# LIST SUBCATEGORIES - ALL APPROVED ROLES
@router.get(
    "/",
    response_model=list[SubcategoryResponse],
)
def get_subcategories(
    category_id: int | None = Query(default=None, gt=0),
    active_only: bool = Query(default=True),
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles("OWNER", "SHOP_ADMIN", "STAFF")
    ),
):
    return subcategory_service.get_subcategories(
        db,
        category_id=category_id,
        active_only=active_only,
    )


# GET SUBCATEGORY BY ID - ALL APPROVED ROLES
@router.get(
    "/{subcategory_id}",
    response_model=SubcategoryResponse,
)
def get_subcategory(
    subcategory_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles("OWNER", "SHOP_ADMIN", "STAFF")
    ),
):
    return subcategory_service.get_subcategory(
        db,
        subcategory_id,
    )


# UPDATE SUBCATEGORY - OWNER ONLY
@router.put(
    "/{subcategory_id}",
    response_model=SubcategoryResponse,
)
def update_subcategory(
    subcategory_id: int,
    data: SubcategoryUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("OWNER")),
):
    return subcategory_service.update_subcategory(
        db,
        subcategory_id,
        data,
    )


# ACTIVATE / DEACTIVATE - OWNER ONLY
@router.patch(
    "/{subcategory_id}/status",
    response_model=SubcategoryResponse,
)
def update_subcategory_status(
    subcategory_id: int,
    data: SubcategoryStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("OWNER")),
):
    return subcategory_service.update_subcategory_status(
        db,
        subcategory_id,
        data,
    )
