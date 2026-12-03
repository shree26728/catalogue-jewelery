
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database import get_db

from app.modules.master.carat_schema import (
    CaratCreate,
    CaratUpdate,
    CaratStatusUpdate,
    CaratResponse,
)

from app.modules.master import carat_service

from app.modules.users.dependencies import require_roles
from app.modules.users.models import User


router = APIRouter(
    prefix="/api/masters/carats",
    tags=["Carat Master"],
)


# CREATE - OWNER ONLY
@router.post(
    "/",
    response_model=CaratResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_carat(
    data: CaratCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("OWNER")),
):
    return carat_service.create_carat(db, data)


# LIST - ALL APPROVED ROLES
@router.get(
    "/",
    response_model=list[CaratResponse],
)
def get_carats(
    active_only: bool = Query(default=True),
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles("OWNER", "SHOP_ADMIN", "STAFF")
    ),
):
    return carat_service.get_carats(
        db,
        active_only=active_only,
    )


# GET BY ID - ALL APPROVED ROLES
@router.get(
    "/{carat_id}",
    response_model=CaratResponse,
)
def get_carat(
    carat_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles("OWNER", "SHOP_ADMIN", "STAFF")
    ),
):
    return carat_service.get_carat(db, carat_id)


# UPDATE - OWNER ONLY
@router.put(
    "/{carat_id}",
    response_model=CaratResponse,
)
def update_carat(
    carat_id: int,
    data: CaratUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("OWNER")),
):
    return carat_service.update_carat(
        db,
        carat_id,
        data,
    )


# ACTIVATE / DEACTIVATE - OWNER ONLY
@router.patch(
    "/{carat_id}/status",
    response_model=CaratResponse,
)
def update_carat_status(
    carat_id: int,
    data: CaratStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("OWNER")),
):
    return carat_service.update_carat_status(
        db,
        carat_id,
        data,
    )
