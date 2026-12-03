
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.modules.master.master import Collection, Subcollection

from app.modules.master.collection_schema import (
    CollectionCreate,
    CollectionUpdate,
    CollectionStatusUpdate,
)


# --------------------------------------------------
# CREATE COLLECTION
# --------------------------------------------------

def create_collection(
    db: Session,
    data: CollectionCreate,
):
    try:
        existing = db.scalar(
            select(Collection).where(
                Collection.code == data.code
            )
        )

        if existing:
            raise HTTPException(
                status_code=409,
                detail="Collection code already exists",
            )

        collection = Collection(**data.model_dump())

        db.add(collection)
        db.commit()
        db.refresh(collection)

        return collection

    except HTTPException:
        db.rollback()
        raise

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Collection creation failed due to duplicate data",
        )


# --------------------------------------------------
# GET ALL COLLECTIONS
# --------------------------------------------------

def get_collections(
    db: Session,
    active_only: bool = False,
):
    statement = select(Collection).order_by(Collection.id.desc())

    if active_only:
        statement = statement.where(
            Collection.is_active.is_(True)
        )

    return db.scalars(statement).all()


# --------------------------------------------------
# GET COLLECTION BY ID
# --------------------------------------------------

def get_collection(
    db: Session,
    collection_id: int,
):
    collection = db.get(Collection, collection_id)

    if collection is None:
        raise HTTPException(
            status_code=404,
            detail="Collection not found",
        )

    return collection


# --------------------------------------------------
# UPDATE COLLECTION
# --------------------------------------------------

def update_collection(
    db: Session,
    collection_id: int,
    data: CollectionUpdate,
):
    try:
        collection = db.scalar(
            select(Collection)
            .where(Collection.id == collection_id)
            .with_for_update()
        )

        if collection is None:
            raise HTTPException(
                status_code=404,
                detail="Collection not found",
            )

        duplicate = db.scalar(
            select(Collection).where(
                Collection.code == data.code,
                Collection.id != collection_id,
            )
        )

        if duplicate:
            raise HTTPException(
                status_code=409,
                detail="Collection code already exists",
            )

        for field, value in data.model_dump().items():
            setattr(collection, field, value)

        db.commit()
        db.refresh(collection)

        return collection

    except HTTPException:
        db.rollback()
        raise

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=409,
            detail="Collection update failed due to duplicate data",
        )


# --------------------------------------------------
# ACTIVATE / DEACTIVATE COLLECTION
# --------------------------------------------------

def update_collection_status(
    db: Session,
    collection_id: int,
    data: CollectionStatusUpdate,
):
    try:
        collection = db.scalar(
            select(Collection)
            .where(Collection.id == collection_id)
            .with_for_update()
        )

        if collection is None:
            raise HTTPException(
                status_code=404,
                detail="Collection not found",
            )

        # Prevent deactivation when active subcollections exist
        if not data.is_active:

            active_subcollection = db.scalar(
                select(Subcollection.id).where(
                    Subcollection.collection_id == collection_id,
                    Subcollection.is_active.is_(True),
                ).limit(1)
            )

            if active_subcollection is not None:
                raise HTTPException(
                    status_code=400,
                    detail=(
                        "Cannot deactivate this collection "
                        "because active subcollections exist"
                    ),
                )

        collection.is_active = data.is_active

        db.commit()
        db.refresh(collection)

        return collection

    except HTTPException:
        db.rollback()
        raise

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=400,
            detail="Collection status update failed",
        )
