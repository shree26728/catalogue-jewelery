
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database import get_db

from app.modules.master.size_schema import (
    SizeCreate,
    SizeUpdate,
    SizeStatusUpdate,
    SizeResponse,
)

from app.modules.master import size_service

from app.modules.users.dependencies import require_roles
from app.modules.users.models import User


router = APIRouter(
    prefix="/api/masters/sizes",
    tags=["Size Master"],
)


# CREATE - OWNER ONLY
@router.post(
    "/",
    response_model=SizeResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_size(
    data: SizeCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("OWNER")),
):
    return size_service.create_size(db, data)


# LIST - ALL APPROVED ROLES
@router.get(
    "/",
    response_model=list[SizeResponse],
)
def get_sizes(
    active_only: bool = Query(default=True),
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles("OWNER", "SHOP_ADMIN", "STAFF")
    ),
):
    return size_service.get_sizes(
        db,
        active_only=active_only,
    )


# GET BY ID - ALL APPROVED ROLES
@router.get(
    "/{size_id}",
    response_model=SizeResponse,
)
def get_size(
    size_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles("OWNER", "SHOP_ADMIN", "STAFF")
    ),
):
    return size_service.get_size(db, size_id)


# UPDATE - OWNER ONLY
@router.put(
    "/{size_id}",
    response_model=SizeResponse,
)
def update_size(
    size_id: int,
    data: SizeUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("OWNER")),
):
    return size_service.update_size(
        db,
        size_id,
        data,
    )


# ACTIVATE / DEACTIVATE - OWNER ONLY
@router.patch(
    "/{size_id}/status",
    response_model=SizeResponse,
)
def update_size_status(
    size_id: int,
    data: SizeStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("OWNER")),
):
    return size_service.update_size_status(
        db,
        size_id,
        data,
    )
