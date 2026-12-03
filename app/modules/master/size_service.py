
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.modules.master.master import Size

from app.modules.master.size_schema import (
    SizeCreate,
    SizeUpdate,
    SizeStatusUpdate,
)


# --------------------------------------------------
# CREATE SIZE
# --------------------------------------------------

def create_size(
    db: Session,
    data: SizeCreate,
):
    try:
        code = data.code.strip().upper()
        name = data.name.strip()

        if not code or not name:
            raise HTTPException(
                status_code=422,
                detail="Size code and name cannot be empty.",
            )

        existing = db.scalar(
            select(Size).where(Size.code == code)
        )

        if existing:
            raise HTTPException(
                status_code=409,
                detail="Size code already exists.",
            )

        size = Size(
            code=code,
            name=name,
            is_active=data.is_active,
        )

        db.add(size)
        db.commit()
        db.refresh(size)

        return size

    except HTTPException:
        db.rollback()
        raise

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Size code already exists or violates a database constraint.",
        )


# --------------------------------------------------
# GET ALL SIZES
# --------------------------------------------------

def get_sizes(
    db: Session,
    active_only: bool = True,
):
    statement = select(Size)

    if active_only:
        statement = statement.where(
            Size.is_active.is_(True)
        )

    statement = statement.order_by(Size.id)

    return db.scalars(statement).all()


# --------------------------------------------------
# GET SIZE BY ID
# --------------------------------------------------

def get_size(
    db: Session,
    size_id: int,
):
    size = db.get(Size, size_id)

    if size is None:
        raise HTTPException(
            status_code=404,
            detail="Size not found.",
        )

    return size


# --------------------------------------------------
# UPDATE SIZE
# --------------------------------------------------

def update_size(
    db: Session,
    size_id: int,
    data: SizeUpdate,
):
    try:
        size = db.scalar(
            select(Size)
            .where(Size.id == size_id)
            .with_for_update()
        )

        if size is None:
            raise HTTPException(
                status_code=404,
                detail="Size not found.",
            )

        code = data.code.strip().upper()
        name = data.name.strip()

        if not code or not name:
            raise HTTPException(
                status_code=422,
                detail="Size code and name cannot be empty.",
            )

        existing = db.scalar(
            select(Size).where(
                Size.code == code,
                Size.id != size_id,
            )
        )

        if existing:
            raise HTTPException(
                status_code=409,
                detail="Size code already exists.",
            )

        size.code = code
        size.name = name

        db.commit()
        db.refresh(size)

        return size

    except HTTPException:
        db.rollback()
        raise

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Size update violates a database constraint.",
        )


# --------------------------------------------------
# ACTIVATE / DEACTIVATE SIZE
# --------------------------------------------------

def update_size_status(
    db: Session,
    size_id: int,
    data: SizeStatusUpdate,
):
    try:
        size = db.scalar(
            select(Size)
            .where(Size.id == size_id)
            .with_for_update()
        )

        if size is None:
            raise HTTPException(
                status_code=404,
                detail="Size not found.",
            )

        size.is_active = data.is_active

        db.commit()
        db.refresh(size)

        return size

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=400,
            detail="Unable to update size status.",
        )
