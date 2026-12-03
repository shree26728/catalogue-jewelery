
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.modules.master.master import Metal
from app.modules.master.metal_schema import (
    MetalCreate,
    MetalUpdate,
)


def create_metal(db: Session, data: MetalCreate):
    try:
        existing = db.scalar(
            select(Metal).where(Metal.code == data.code)
        )

        if existing:
            raise HTTPException(
                status_code=409,
                detail="Metal code already exists",
            )

        metal = Metal(**data.model_dump())

        db.add(metal)
        db.commit()
        db.refresh(metal)

        return metal

    except HTTPException:
        db.rollback()
        raise

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Metal code already exists",
        )


def get_metals(
    db: Session,
    active_only: bool = True,
):
    statement = select(Metal).order_by(Metal.id)

    if active_only:
        statement = statement.where(
            Metal.is_active.is_(True)
        )

    return db.scalars(statement).all()


def get_metal(db: Session, metal_id: int):
    metal = db.get(Metal, metal_id)

    if metal is None:
        raise HTTPException(
            status_code=404,
            detail="Metal not found",
        )

    return metal


def update_metal(
    db: Session,
    metal_id: int,
    data: MetalUpdate,
):
    try:
        metal = db.scalar(
            select(Metal)
            .where(Metal.id == metal_id)
            .with_for_update()
        )

        if metal is None:
            raise HTTPException(
                status_code=404,
                detail="Metal not found",
            )

        update_data = data.model_dump(exclude_unset=True)

        if update_data.get("code") is not None:
            existing = db.scalar(
                select(Metal).where(
                    Metal.code == update_data["code"],
                    Metal.id != metal_id,
                )
            )

            if existing:
                raise HTTPException(
                    status_code=409,
                    detail="Metal code already exists",
                )

        for key, value in update_data.items():
            setattr(metal, key, value)

        db.commit()
        db.refresh(metal)

        return metal

    except HTTPException:
        db.rollback()
        raise

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Metal code already exists",
        )


def deactivate_metal(db: Session, metal_id: int):
    try:
        metal = db.scalar(
            select(Metal)
            .where(Metal.id == metal_id)
            .with_for_update()
        )

        if metal is None:
            raise HTTPException(
                status_code=404,
                detail="Metal not found",
            )

        metal.is_active = False

        db.commit()
        db.refresh(metal)

        return metal

    except HTTPException:
        db.rollback()
        raise

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=400,
            detail="Unable to deactivate this metal",
        )
