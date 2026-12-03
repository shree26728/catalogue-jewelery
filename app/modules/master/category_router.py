
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database import get_db

from app.modules.master.category_schema import (
    CategoryCreate,
    CategoryUpdate,
    CategoryStatusUpdate,
    CategoryResponse,
)

from app.modules.master.category_service import (
    get_categories,
    get_category_by_id,
    create_category,
    update_category,
    update_category_status,
)

from app.modules.users.dependencies import require_roles
from app.modules.users.models import User


router = APIRouter(
    prefix="/api/masters/categories",
    tags=["Category Master"],
)


# CREATE CATEGORY - OWNER ONLY
@router.post(
    "/",
    response_model=CategoryResponse,
    status_code=status.HTTP_201_CREATED,
)
def add_category(
    data: CategoryCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("OWNER")),
):
    return create_category(db, data)


# LIST CATEGORIES - ALL APPROVED ROLES
@router.get(
    "/",
    response_model=list[CategoryResponse],
)
def list_categories(
    active_only: bool = Query(default=True),
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles("OWNER", "SHOP_ADMIN", "STAFF")
    ),
):
    return get_categories(db, active_only)


# GET CATEGORY BY ID - ALL APPROVED ROLES
@router.get(
    "/{category_id}",
    response_model=CategoryResponse,
)
def get_category(
    category_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles("OWNER", "SHOP_ADMIN", "STAFF")
    ),
):
    return get_category_by_id(db, category_id)


# UPDATE CATEGORY - OWNER ONLY
@router.put(
    "/{category_id}",
    response_model=CategoryResponse,
)
def edit_category(
    category_id: int,
    data: CategoryUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("OWNER")),
):
    return update_category(db, category_id, data)


# ACTIVATE / DEACTIVATE CATEGORY - OWNER ONLY
@router.patch(
    "/{category_id}/status",
    response_model=CategoryResponse,
)
def change_category_status(
    category_id: int,
    data: CategoryStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("OWNER")),
):
    return update_category_status(
        db,
        category_id,
        data.is_active,
    )
