
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.modules.master.master import Style

from app.modules.master.style_schema import (
    StyleCreate,
    StyleUpdate,
    StyleStatusUpdate,
)


# --------------------------------------------------
# CREATE STYLE
# --------------------------------------------------

def create_style(
    db: Session,
    data: StyleCreate,
):
    try:
        code = data.code.strip().upper()
        name = data.name.strip()

        if not code or not name:
            raise HTTPException(
                status_code=422,
                detail="Style code and name cannot be empty.",
            )

        existing = db.scalar(
            select(Style).where(Style.code == code)
        )

        if existing:
            raise HTTPException(
                status_code=409,
                detail="Style code already exists.",
            )

        style = Style(
            code=code,
            name=name,
            is_active=data.is_active,
        )

        db.add(style)
        db.commit()
        db.refresh(style)

        return style

    except HTTPException:
        db.rollback()
        raise

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Style code already exists or violates a database constraint.",
        )


# --------------------------------------------------
# GET ALL STYLES
# --------------------------------------------------

def get_styles(
    db: Session,
    active_only: bool = True,
):
    statement = select(Style)

    if active_only:
        statement = statement.where(
            Style.is_active.is_(True)
        )

    statement = statement.order_by(Style.id)

    return db.scalars(statement).all()


# --------------------------------------------------
# GET STYLE BY ID
# --------------------------------------------------

def get_style(
    db: Session,
    style_id: int,
):
    style = db.get(Style, style_id)

    if style is None:
        raise HTTPException(
            status_code=404,
            detail="Style not found.",
        )

    return style


# --------------------------------------------------
# UPDATE STYLE
# --------------------------------------------------

def update_style(
    db: Session,
    style_id: int,
    data: StyleUpdate,
):
    try:
        style = db.scalar(
            select(Style)
            .where(Style.id == style_id)
            .with_for_update()
        )

        if style is None:
            raise HTTPException(
                status_code=404,
                detail="Style not found.",
            )

        code = data.code.strip().upper()
        name = data.name.strip()

        if not code or not name:
            raise HTTPException(
                status_code=422,
                detail="Style code and name cannot be empty.",
            )

        existing = db.scalar(
            select(Style).where(
                Style.code == code,
                Style.id != style_id,
            )
        )

        if existing:
            raise HTTPException(
                status_code=409,
                detail="Style code already exists.",
            )

        style.code = code
        style.name = name

        db.commit()
        db.refresh(style)

        return style

    except HTTPException:
        db.rollback()
        raise

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Style update violates a database constraint.",
        )


# --------------------------------------------------
# ACTIVATE / DEACTIVATE STYLE
# --------------------------------------------------

def update_style_status(
    db: Session,
    style_id: int,
    data: StyleStatusUpdate,
):
    try:
        style = db.scalar(
            select(Style)
            .where(Style.id == style_id)
            .with_for_update()
        )

        if style is None:
            raise HTTPException(
                status_code=404,
                detail="Style not found.",
            )

        style.is_active = data.is_active

        db.commit()
        db.refresh(style)

        return style

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=400,
            detail="Unable to update style status.",
        )
