
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.modules.master.master import Carat

from app.modules.master.carat_schema import (
    CaratCreate,
    CaratUpdate,
    CaratStatusUpdate,
)


# --------------------------------------------------
# CREATE CARAT
# --------------------------------------------------

def create_carat(
    db: Session,
    data: CaratCreate,
):
    try:
        code = data.code.strip().upper()
        name = data.name.strip()

        if not code or not name:
            raise HTTPException(
                status_code=422,
                detail="Carat code and name cannot be empty.",
            )

        existing = db.scalar(
            select(Carat).where(Carat.code == code)
        )

        if existing:
            raise HTTPException(
                status_code=409,
                detail="Carat code already exists.",
            )

        carat = Carat(
            code=code,
            name=name,
            is_active=data.is_active,
        )

        db.add(carat)
        db.commit()
        db.refresh(carat)

        return carat

    except HTTPException:
        db.rollback()
        raise

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Carat code already exists or violates a database constraint.",
        )


# --------------------------------------------------
# GET ALL CARATS
# --------------------------------------------------

def get_carats(
    db: Session,
    active_only: bool = True,
):
    statement = select(Carat)

    if active_only:
        statement = statement.where(
            Carat.is_active.is_(True)
        )

    statement = statement.order_by(Carat.id)

    return db.scalars(statement).all()


# --------------------------------------------------
# GET CARAT BY ID
# --------------------------------------------------

def get_carat(
    db: Session,
    carat_id: int,
):
    carat = db.get(Carat, carat_id)

    if carat is None:
        raise HTTPException(
            status_code=404,
            detail="Carat not found.",
        )

    return carat


# --------------------------------------------------
# UPDATE CARAT
# --------------------------------------------------

def update_carat(
    db: Session,
    carat_id: int,
    data: CaratUpdate,
):
    try:
        carat = db.scalar(
            select(Carat)
            .where(Carat.id == carat_id)
            .with_for_update()
        )

        if carat is None:
            raise HTTPException(
                status_code=404,
                detail="Carat not found.",
            )

        code = data.code.strip().upper()
        name = data.name.strip()

        if not code or not name:
            raise HTTPException(
                status_code=422,
                detail="Carat code and name cannot be empty.",
            )

        existing = db.scalar(
            select(Carat).where(
                Carat.code == code,
                Carat.id != carat_id,
            )
        )

        if existing:
            raise HTTPException(
                status_code=409,
                detail="Carat code already exists.",
            )

        carat.code = code
        carat.name = name

        db.commit()
        db.refresh(carat)

        return carat

    except HTTPException:
        db.rollback()
        raise

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Carat update violates a database constraint.",
        )


# --------------------------------------------------
# ACTIVATE / DEACTIVATE CARAT
# --------------------------------------------------

def update_carat_status(
    db: Session,
    carat_id: int,
    data: CaratStatusUpdate,
):
    try:
        carat = db.scalar(
            select(Carat)
            .where(Carat.id == carat_id)
            .with_for_update()
        )

        if carat is None:
            raise HTTPException(
                status_code=404,
                detail="Carat not found.",
            )

        carat.is_active = data.is_active

        db.commit()
        db.refresh(carat)

        return carat

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=400,
            detail="Unable to update carat status.",
        )
