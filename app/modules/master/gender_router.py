
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database import get_db

from app.modules.master.gender_schema import (
    GenderCreate,
    GenderUpdate,
    GenderStatusUpdate,
    GenderResponse,
)

from app.modules.master import gender_service

from app.modules.users.dependencies import require_roles
from app.modules.users.models import User


router = APIRouter(
    prefix="/api/masters/genders",
    tags=["Gender Master"],
)


# CREATE - OWNER ONLY
@router.post(
    "/",
    response_model=GenderResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_gender(
    data: GenderCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("OWNER")),
):
    return gender_service.create_gender(db, data)


# LIST - ALL APPROVED ROLES
@router.get(
    "/",
    response_model=list[GenderResponse],
)
def get_genders(
    active_only: bool = Query(default=True),
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles("OWNER", "SHOP_ADMIN", "STAFF")
    ),
):
    return gender_service.get_genders(
        db,
        active_only=active_only,
    )


# GET BY ID - ALL APPROVED ROLES
@router.get(
    "/{gender_id}",
    response_model=GenderResponse,
)
def get_gender(
    gender_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles("OWNER", "SHOP_ADMIN", "STAFF")
    ),
):
    return gender_service.get_gender(db, gender_id)


# UPDATE - OWNER ONLY
@router.put(
    "/{gender_id}",
    response_model=GenderResponse,
)
def update_gender(
    gender_id: int,
    data: GenderUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("OWNER")),
):
    return gender_service.update_gender(
        db,
        gender_id,
        data,
    )


# ACTIVATE / DEACTIVATE - OWNER ONLY
@router.patch(
    "/{gender_id}/status",
    response_model=GenderResponse,
)
def update_gender_status(
    gender_id: int,
    data: GenderStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("OWNER")),
):
    return gender_service.update_gender_status(
        db,
        gender_id,
        data,
    )
