
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database import get_db

from app.modules.master.color_schema import (
    ColorCreate,
    ColorUpdate,
    ColorStatusUpdate,
    ColorResponse,
)

from app.modules.master import color_service

from app.modules.users.dependencies import require_roles
from app.modules.users.models import User


router = APIRouter(
    prefix="/api/masters/colors",
    tags=["Color Master"],
)


# CREATE - OWNER ONLY
@router.post(
    "/",
    response_model=ColorResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_color(
    data: ColorCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("OWNER")),
):
    return color_service.create_color(db, data)


# LIST - ALL APPROVED ROLES
@router.get(
    "/",
    response_model=list[ColorResponse],
)
def get_colors(
    active_only: bool = Query(default=True),
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles("OWNER", "SHOP_ADMIN", "STAFF")
    ),
):
    return color_service.get_colors(
        db,
        active_only=active_only,
    )


# GET BY ID - ALL APPROVED ROLES
@router.get(
    "/{color_id}",
    response_model=ColorResponse,
)
def get_color(
    color_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles("OWNER", "SHOP_ADMIN", "STAFF")
    ),
):
    return color_service.get_color(db, color_id)


# UPDATE - OWNER ONLY
@router.put(
    "/{color_id}",
    response_model=ColorResponse,
)
def update_color(
    color_id: int,
    data: ColorUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("OWNER")),
):
    return color_service.update_color(
        db,
        color_id,
        data,
    )


# ACTIVATE / DEACTIVATE - OWNER ONLY
@router.patch(
    "/{color_id}/status",
    response_model=ColorResponse,
)
def update_color_status(
    color_id: int,
    data: ColorStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("OWNER")),
):
    return color_service.update_color_status(
        db,
        color_id,
        data,
    )
