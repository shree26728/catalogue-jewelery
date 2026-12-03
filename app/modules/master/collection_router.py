
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database import get_db

from app.modules.master.collection_schema import (
    CollectionCreate,
    CollectionUpdate,
    CollectionStatusUpdate,
    CollectionResponse,
)

from app.modules.master import collection_service

from app.modules.users.dependencies import require_roles
from app.modules.users.models import User


router = APIRouter(
    prefix="/api/masters/collections",
    tags=["Collection Master"],
)


# --------------------------------------------------
# CREATE COLLECTION
# OWNER ONLY
# --------------------------------------------------

@router.post(
    "/",
    response_model=CollectionResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_collection(
    data: CollectionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("OWNER")),
):
    return collection_service.create_collection(db, data)


# --------------------------------------------------
# GET ALL COLLECTIONS
# OWNER / SHOP_ADMIN / STAFF
# --------------------------------------------------

@router.get(
    "/",
    response_model=list[CollectionResponse],
)
def get_collections(
    active_only: bool = Query(default=False),
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles("OWNER", "SHOP_ADMIN", "STAFF")
    ),
):
    return collection_service.get_collections(
        db,
        active_only=active_only,
    )


# --------------------------------------------------
# GET COLLECTION BY ID
# OWNER / SHOP_ADMIN / STAFF
# --------------------------------------------------

@router.get(
    "/{collection_id}",
    response_model=CollectionResponse,
)
def get_collection(
    collection_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles("OWNER", "SHOP_ADMIN", "STAFF")
    ),
):
    return collection_service.get_collection(
        db,
        collection_id,
    )


# --------------------------------------------------
# UPDATE COLLECTION
# OWNER ONLY
# --------------------------------------------------

@router.put(
    "/{collection_id}",
    response_model=CollectionResponse,
)
def update_collection(
    collection_id: int,
    data: CollectionUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("OWNER")),
):
    return collection_service.update_collection(
        db,
        collection_id,
        data,
    )


# --------------------------------------------------
# ACTIVATE / DEACTIVATE COLLECTION
# OWNER ONLY
# --------------------------------------------------

@router.patch(
    "/{collection_id}/status",
    response_model=CollectionResponse,
)
def update_collection_status(
    collection_id: int,
    data: CollectionStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("OWNER")),
):
    return collection_service.update_collection_status(
        db,
        collection_id,
        data,
    )
