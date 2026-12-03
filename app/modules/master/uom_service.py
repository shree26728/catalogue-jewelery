
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.modules.master.master import UOM
from app.modules.master.uom_schema import (
    UOMCreate,
    UOMUpdate,
)


# --------------------------------------------------
# CREATE UOM
# --------------------------------------------------

def create_uom(
    db: Session,
    data: UOMCreate,
):
    try:
        code = data.code.strip().upper()
        name = data.name.strip()

        if not code or not name:
            raise HTTPException(
                status_code=422,
                detail="UOM code and name cannot be empty.",
            )

        existing = db.scalar(
            select(UOM).where(UOM.code == code)
        )

        if existing:
            raise HTTPException(
                status_code=409,
                detail=f"UOM code '{code}' already exists.",
            )

        uom = UOM(
            code=code,
            name=name,
            is_active=data.is_active,
        )

        db.add(uom)
        db.commit()
        db.refresh(uom)

        return uom

    except HTTPException:
        db.rollback()
        raise

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail=f"UOM code '{code}' already exists or violates a database constraint.",
        )


# --------------------------------------------------
# GET ALL UOMS
# --------------------------------------------------

def get_uoms(
    db: Session,
    active_only: bool = True,
):
    statement = select(UOM)

    if active_only:
        statement = statement.where(
            UOM.is_active.is_(True)
        )

    statement = statement.order_by(UOM.id)

    return db.scalars(statement).all()


# --------------------------------------------------
# GET UOM BY ID
# --------------------------------------------------

def get_uom_by_id(
    db: Session,
    uom_id: int,
):
    uom = db.get(UOM, uom_id)

    if uom is None:
        raise HTTPException(
            status_code=404,
            detail="UOM not found.",
        )

    return uom


# --------------------------------------------------
# UPDATE UOM
# --------------------------------------------------

def update_uom(
    db: Session,
    uom_id: int,
    data: UOMUpdate,
):
    try:
        uom = db.scalar(
            select(UOM)
            .where(UOM.id == uom_id)
            .with_for_update()
        )

        if uom is None:
            raise HTTPException(
                status_code=404,
                detail="UOM not found.",
            )

        code = data.code.strip().upper()
        name = data.name.strip()

        if not code or not name:
            raise HTTPException(
                status_code=422,
                detail="UOM code and name cannot be empty.",
            )

        existing = db.scalar(
            select(UOM).where(
                UOM.code == code,
                UOM.id != uom_id,
            )
        )

        if existing:
            raise HTTPException(
                status_code=409,
                detail=f"UOM code '{code}' already exists.",
            )

        uom.code = code
        uom.name = name

        db.commit()
        db.refresh(uom)

        return uom

    except HTTPException:
        db.rollback()
        raise

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="UOM update violates a database constraint.",
        )


# --------------------------------------------------
# ACTIVATE / DEACTIVATE UOM
# --------------------------------------------------

def update_uom_status(
    db: Session,
    uom_id: int,
    is_active: bool,
):
    try:
        uom = db.scalar(
            select(UOM)
            .where(UOM.id == uom_id)
            .with_for_update()
        )

        if uom is None:
            raise HTTPException(
                status_code=404,
                detail="UOM not found.",
            )

        uom.is_active = is_active

        db.commit()
        db.refresh(uom)

        return uom

    except HTTPException:
        db.rollback()
        raise

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=400,
            detail="Unable to update UOM status.",
        )
