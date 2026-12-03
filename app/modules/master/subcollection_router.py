
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database import get_db

from app.modules.master.subcollection_schema import (
    SubcollectionCreate,
    SubcollectionUpdate,
    SubcollectionStatusUpdate,
    SubcollectionResponse,
)

from app.modules.master import subcollection_service

from app.modules.users.dependencies import require_roles
from app.modules.users.models import User


router = APIRouter(
    prefix="/api/masters/subcollections",
    tags=["Subcollection Master"],
)


# CREATE - OWNER ONLY
@router.post(
    "/",
    response_model=SubcollectionResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_subcollection(
    data: SubcollectionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("OWNER")),
):
    return subcollection_service.create_subcollection(db, data)


# LIST - ALL APPROVED ROLES
@router.get(
    "/",
    response_model=list[SubcollectionResponse],
)
def get_subcollections(
    collection_id: int | None = Query(default=None, gt=0),
    active_only: bool = Query(default=True),
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles("OWNER", "SHOP_ADMIN", "STAFF")
    ),
):
    return subcollection_service.get_subcollections(
        db,
        collection_id=collection_id,
        active_only=active_only,
    )


# GET BY ID - ALL APPROVED ROLES
@router.get(
    "/{subcollection_id}",
    response_model=SubcollectionResponse,
)
def get_subcollection(
    subcollection_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles("OWNER", "SHOP_ADMIN", "STAFF")
    ),
):
    return subcollection_service.get_subcollection(
        db,
        subcollection_id,
    )


# UPDATE - OWNER ONLY
@router.put(
    "/{subcollection_id}",
    response_model=SubcollectionResponse,
)
def update_subcollection(
    subcollection_id: int,
    data: SubcollectionUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("OWNER")),
):
    return subcollection_service.update_subcollection(
        db,
        subcollection_id,
        data,
    )


# ACTIVATE / DEACTIVATE - OWNER ONLY
@router.patch(
    "/{subcollection_id}/status",
    response_model=SubcollectionResponse,
)
def update_subcollection_status(
    subcollection_id: int,
    data: SubcollectionStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("OWNER")),
):
    return subcollection_service.update_subcollection_status(
        db,
        subcollection_id,
        data,
    )
