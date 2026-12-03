
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database.session import get_db

from app.modules.master.metal_schema import (
    MetalCreate,
    MetalUpdate,
    MetalResponse,
)

from app.modules.master import metal_service

from app.modules.users.dependencies import require_roles
from app.modules.users.models import User


router = APIRouter(
    prefix="/api/masters/metals",
    tags=["Metal Master"],
)


# CREATE METAL - OWNER ONLY
@router.post(
    "/",
    response_model=MetalResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_metal(
    data: MetalCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("OWNER")),
):
    return metal_service.create_metal(db, data)


# GET ALL METALS - ALL APPROVED ROLES
@router.get(
    "/",
    response_model=list[MetalResponse],
)
def get_metals(
    active_only: bool = Query(default=True),
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles("OWNER", "SHOP_ADMIN", "STAFF")
    ),
):
    return metal_service.get_metals(
        db,
        active_only=active_only,
    )


# GET METAL BY ID - ALL APPROVED ROLES
@router.get(
    "/{metal_id}",
    response_model=MetalResponse,
)
def get_metal(
    metal_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles("OWNER", "SHOP_ADMIN", "STAFF")
    ),
):
    return metal_service.get_metal(db, metal_id)


# UPDATE METAL - OWNER ONLY
@router.put(
    "/{metal_id}",
    response_model=MetalResponse,
)
def update_metal(
    metal_id: int,
    data: MetalUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("OWNER")),
):
    return metal_service.update_metal(
        db,
        metal_id,
        data,
    )


# DEACTIVATE METAL - OWNER ONLY
@router.patch(
    "/{metal_id}/deactivate",
    response_model=MetalResponse,
)
def deactivate_metal(
    metal_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("OWNER")),
):
    return metal_service.deactivate_metal(db, metal_id)
