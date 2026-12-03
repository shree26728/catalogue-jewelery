
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.modules.master.master import Collection, Subcollection

from app.modules.master.subcollection_schema import (
    SubcollectionCreate,
    SubcollectionUpdate,
    SubcollectionStatusUpdate,
)


# --------------------------------------------------
# CREATE SUBCOLLECTION
# --------------------------------------------------

def create_subcollection(
    db: Session,
    data: SubcollectionCreate,
):
    try:
        code = data.code.strip().upper()
        name = data.name.strip()

        if not code or not name:
            raise HTTPException(
                status_code=422,
                detail="Subcollection code and name cannot be empty.",
            )

        # Validate parent collection
        collection = db.scalar(
            select(Collection)
            .where(Collection.id == data.collection_id)
            .with_for_update()
        )

        if collection is None:
            raise HTTPException(
                status_code=404,
                detail="Collection not found.",
            )

        if not collection.is_active:
            raise HTTPException(
                status_code=400,
                detail="Cannot create a subcollection under an inactive collection.",
            )

        # Duplicate code within the same collection
        existing = db.scalar(
            select(Subcollection).where(
                Subcollection.collection_id == data.collection_id,
                Subcollection.code == code,
            )
        )

        if existing:
            raise HTTPException(
                status_code=409,
                detail="This subcollection code already exists under this collection.",
            )

        subcollection = Subcollection(
            collection_id=data.collection_id,
            code=code,
            name=name,
            is_active=data.is_active,
        )

        db.add(subcollection)
        db.commit()
        db.refresh(subcollection)

        return subcollection

    except HTTPException:
        db.rollback()
        raise

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Subcollection already exists or violates a database constraint.",
        )


# --------------------------------------------------
# GET ALL SUBCOLLECTIONS
# --------------------------------------------------

def get_subcollections(
    db: Session,
    collection_id: int | None = None,
    active_only: bool = True,
):
    statement = select(Subcollection)

    if collection_id is not None:
        statement = statement.where(
            Subcollection.collection_id == collection_id
        )

    if active_only:
        statement = statement.where(
            Subcollection.is_active.is_(True)
        )

    statement = statement.order_by(Subcollection.id)

    return db.scalars(statement).all()


# --------------------------------------------------
# GET SUBCOLLECTION BY ID
# --------------------------------------------------

def get_subcollection(
    db: Session,
    subcollection_id: int,
):
    subcollection = db.get(Subcollection, subcollection_id)

    if subcollection is None:
        raise HTTPException(
            status_code=404,
            detail="Subcollection not found.",
        )

    return subcollection


# --------------------------------------------------
# UPDATE SUBCOLLECTION
# --------------------------------------------------

def update_subcollection(
    db: Session,
    subcollection_id: int,
    data: SubcollectionUpdate,
):
    try:
        subcollection = db.scalar(
            select(Subcollection)
            .where(Subcollection.id == subcollection_id)
            .with_for_update()
        )

        if subcollection is None:
            raise HTTPException(
                status_code=404,
                detail="Subcollection not found.",
            )

        code = data.code.strip().upper()
        name = data.name.strip()

        if not code or not name:
            raise HTTPException(
                status_code=422,
                detail="Subcollection code and name cannot be empty.",
            )

        existing = db.scalar(
            select(Subcollection).where(
                Subcollection.collection_id == subcollection.collection_id,
                Subcollection.code == code,
                Subcollection.id != subcollection_id,
            )
        )

        if existing:
            raise HTTPException(
                status_code=409,
                detail="This subcollection code already exists under this collection.",
            )

        subcollection.code = code
        subcollection.name = name

        db.commit()
        db.refresh(subcollection)

        return subcollection

    except HTTPException:
        db.rollback()
        raise

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Subcollection update violates a database constraint.",
        )


# --------------------------------------------------
# ACTIVATE / DEACTIVATE SUBCOLLECTION
# --------------------------------------------------

def update_subcollection_status(
    db: Session,
    subcollection_id: int,
    data: SubcollectionStatusUpdate,
):
    try:
        subcollection = db.scalar(
            select(Subcollection)
            .where(Subcollection.id == subcollection_id)
            .with_for_update()
        )

        if subcollection is None:
            raise HTTPException(
                status_code=404,
                detail="Subcollection not found.",
            )

        # Validate parent before activation
        if data.is_active:
            collection = db.scalar(
                select(Collection)
                .where(Collection.id == subcollection.collection_id)
                .with_for_update()
            )

            if collection is None:
                raise HTTPException(
                    status_code=404,
                    detail="Parent collection not found.",
                )

            if not collection.is_active:
                raise HTTPException(
                    status_code=400,
                    detail="Cannot activate a subcollection under an inactive collection.",
                )

        subcollection.is_active = data.is_active

        db.commit()
        db.refresh(subcollection)

        return subcollection

    except HTTPException:
        db.rollback()
        raise

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=400,
            detail="Unable to update subcollection status.",
        )
