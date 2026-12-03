
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database import get_db

from app.modules.master.style_schema import (
    StyleCreate,
    StyleUpdate,
    StyleStatusUpdate,
    StyleResponse,
)

from app.modules.master import style_service

from app.modules.users.dependencies import require_roles
from app.modules.users.models import User


router = APIRouter(
    prefix="/api/masters/styles",
    tags=["Style Master"],
)


# CREATE - OWNER ONLY
@router.post(
    "/",
    response_model=StyleResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_style(
    data: StyleCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("OWNER")),
):
    return style_service.create_style(db, data)


# LIST - ALL APPROVED ROLES
@router.get(
    "/",
    response_model=list[StyleResponse],
)
def get_styles(
    active_only: bool = Query(default=True),
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles("OWNER", "SHOP_ADMIN", "STAFF")
    ),
):
    return style_service.get_styles(
        db,
        active_only=active_only,
    )


# GET BY ID - ALL APPROVED ROLES
@router.get(
    "/{style_id}",
    response_model=StyleResponse,
)
def get_style(
    style_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles("OWNER", "SHOP_ADMIN", "STAFF")
    ),
):
    return style_service.get_style(db, style_id)


# UPDATE - OWNER ONLY
@router.put(
    "/{style_id}",
    response_model=StyleResponse,
)
def update_style(
    style_id: int,
    data: StyleUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("OWNER")),
):
    return style_service.update_style(
        db,
        style_id,
        data,
    )


# ACTIVATE / DEACTIVATE - OWNER ONLY
@router.patch(
    "/{style_id}/status",
    response_model=StyleResponse,
)
def update_style_status(
    style_id: int,
    data: StyleStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("OWNER")),
):
    return style_service.update_style_status(
        db,
        style_id,
        data,
    )
