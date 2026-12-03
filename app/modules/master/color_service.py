
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.modules.master.master import Color

from app.modules.master.color_schema import (
    ColorCreate,
    ColorUpdate,
    ColorStatusUpdate,
)


# --------------------------------------------------
# CREATE COLOR
# --------------------------------------------------

def create_color(
    db: Session,
    data: ColorCreate,
):
    try:
        code = data.code.strip().upper()
        name = data.name.strip()

        if not code or not name:
            raise HTTPException(
                status_code=422,
                detail="Color code and name cannot be empty.",
            )

        existing = db.scalar(
            select(Color).where(Color.code == code)
        )

        if existing:
            raise HTTPException(
                status_code=409,
                detail="Color code already exists.",
            )

        color = Color(
            code=code,
            name=name,
            is_active=data.is_active,
        )

        db.add(color)
        db.commit()
        db.refresh(color)

        return color

    except HTTPException:
        db.rollback()
        raise

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Color code already exists or violates a database constraint.",
        )


# --------------------------------------------------
# GET ALL COLORS
# --------------------------------------------------

def get_colors(
    db: Session,
    active_only: bool = True,
):
    statement = select(Color)

    if active_only:
        statement = statement.where(
            Color.is_active.is_(True)
        )

    statement = statement.order_by(Color.id)

    return db.scalars(statement).all()


# --------------------------------------------------
# GET COLOR BY ID
# --------------------------------------------------

def get_color(
    db: Session,
    color_id: int,
):
    color = db.get(Color, color_id)

    if color is None:
        raise HTTPException(
            status_code=404,
            detail="Color not found.",
        )

    return color


# --------------------------------------------------
# UPDATE COLOR
# --------------------------------------------------

def update_color(
    db: Session,
    color_id: int,
    data: ColorUpdate,
):
    try:
        color = db.scalar(
            select(Color)
            .where(Color.id == color_id)
            .with_for_update()
        )

        if color is None:
            raise HTTPException(
                status_code=404,
                detail="Color not found.",
            )

        code = data.code.strip().upper()
        name = data.name.strip()

        if not code or not name:
            raise HTTPException(
                status_code=422,
                detail="Color code and name cannot be empty.",
            )

        existing = db.scalar(
            select(Color).where(
                Color.code == code,
                Color.id != color_id,
            )
        )

        if existing:
            raise HTTPException(
                status_code=409,
                detail="Color code already exists.",
            )

        color.code = code
        color.name = name

        db.commit()
        db.refresh(color)

        return color

    except HTTPException:
        db.rollback()
        raise

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Color update violates a database constraint.",
        )


# --------------------------------------------------
# ACTIVATE / DEACTIVATE COLOR
# --------------------------------------------------

def update_color_status(
    db: Session,
    color_id: int,
    data: ColorStatusUpdate,
):
    try:
        color = db.scalar(
            select(Color)
            .where(Color.id == color_id)
            .with_for_update()
        )

        if color is None:
            raise HTTPException(
                status_code=404,
                detail="Color not found.",
            )

        color.is_active = data.is_active

        db.commit()
        db.refresh(color)

        return color

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=400,
            detail="Unable to update color status.",
        )
