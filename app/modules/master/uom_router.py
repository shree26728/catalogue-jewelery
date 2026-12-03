
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database import get_db

from app.modules.master.uom_schema import (
    UOMCreate,
    UOMUpdate,
    UOMStatusUpdate,
    UOMResponse,
)

from app.modules.master import uom_service

from app.modules.users.dependencies import require_roles
from app.modules.users.models import User


router = APIRouter(
    prefix="/api/masters/uoms",
    tags=["UOM Master"],
)


# CREATE - OWNER ONLY
@router.post(
    "/",
    response_model=UOMResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_uom(
    data: UOMCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("OWNER")),
):
    return uom_service.create_uom(db, data)


# LIST - ALL APPROVED ROLES
@router.get(
    "/",
    response_model=list[UOMResponse],
)
def get_uoms(
    active_only: bool = Query(default=True),
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles("OWNER", "SHOP_ADMIN", "STAFF")
    ),
):
    return uom_service.get_uoms(
        db,
        active_only=active_only,
    )


# GET BY ID - ALL APPROVED ROLES
@router.get(
    "/{uom_id}",
    response_model=UOMResponse,
)
def get_uom(
    uom_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles("OWNER", "SHOP_ADMIN", "STAFF")
    ),
):
    return uom_service.get_uom_by_id(db, uom_id)


# UPDATE - OWNER ONLY
@router.put(
    "/{uom_id}",
    response_model=UOMResponse,
)
def update_uom(
    uom_id: int,
    data: UOMUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("OWNER")),
):
    return uom_service.update_uom(
        db,
        uom_id,
        data,
    )


# ACTIVATE / DEACTIVATE - OWNER ONLY
@router.patch(
    "/{uom_id}/status",
    response_model=UOMResponse,
)
def update_uom_status(
    uom_id: int,
    data: UOMStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("OWNER")),
):
    return uom_service.update_uom_status(
        db,
        uom_id,
        data.is_active,
    )
