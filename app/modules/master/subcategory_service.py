
from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.modules.master.master import Category, Subcategory

from app.modules.master.subcategory_Schema import (
    SubcategoryCreate,
    SubcategoryUpdate,
    SubcategoryStatusUpdate,
)


# --------------------------------------------------
# CREATE SUBCATEGORY
# --------------------------------------------------

def create_subcategory(
    db: Session,
    data: SubcategoryCreate,
):
    try:
        code = data.code.strip().upper()
        name = data.name.strip()

        if not code or not name:
            raise HTTPException(
                status_code=422,
                detail="Subcategory code and name cannot be empty.",
            )

        # Validate parent category
        category = db.scalar(
            select(Category)
            .where(Category.id == data.category_id)
            .with_for_update()
        )

        if category is None:
            raise HTTPException(
                status_code=404,
                detail="Category not found.",
            )

        if not category.is_active:
            raise HTTPException(
                status_code=400,
                detail="Cannot create a subcategory under an inactive category.",
            )

        # Duplicate code check within the same category
        existing = db.scalar(
            select(Subcategory).where(
                Subcategory.category_id == data.category_id,
                Subcategory.code == code,
            )
        )

        if existing:
            raise HTTPException(
                status_code=409,
                detail="This subcategory code already exists under this category.",
            )

        subcategory = Subcategory(
            category_id=data.category_id,
            code=code,
            name=name,
            is_active=data.is_active,
        )

        db.add(subcategory)
        db.commit()
        db.refresh(subcategory)

        return subcategory

    except HTTPException:
        db.rollback()
        raise

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Subcategory already exists or violates a database constraint.",
        )


# --------------------------------------------------
# GET ALL SUBCATEGORIES
# --------------------------------------------------

def get_subcategories(
    db: Session,
    category_id: int | None = None,
    active_only: bool = True,
):
    statement = select(Subcategory)

    if category_id is not None:
        statement = statement.where(
            Subcategory.category_id == category_id
        )

    if active_only:
        statement = statement.where(
            Subcategory.is_active.is_(True)
        )

    statement = statement.order_by(Subcategory.id)

    return db.scalars(statement).all()


# --------------------------------------------------
# GET SUBCATEGORY BY ID
# --------------------------------------------------

def get_subcategory(
    db: Session,
    subcategory_id: int,
):
    subcategory = db.get(Subcategory, subcategory_id)

    if subcategory is None:
        raise HTTPException(
            status_code=404,
            detail="Subcategory not found.",
        )

    return subcategory


# --------------------------------------------------
# UPDATE SUBCATEGORY
# --------------------------------------------------

def update_subcategory(
    db: Session,
    subcategory_id: int,
    data: SubcategoryUpdate,
):
    try:
        subcategory = db.scalar(
            select(Subcategory)
            .where(Subcategory.id == subcategory_id)
            .with_for_update()
        )

        if subcategory is None:
            raise HTTPException(
                status_code=404,
                detail="Subcategory not found.",
            )

        code = data.code.strip().upper()
        name = data.name.strip()

        if not code or not name:
            raise HTTPException(
                status_code=422,
                detail="Subcategory code and name cannot be empty.",
            )

        # Duplicate check within the same parent category
        existing = db.scalar(
            select(Subcategory).where(
                Subcategory.category_id == subcategory.category_id,
                Subcategory.code == code,
                Subcategory.id != subcategory_id,
            )
        )

        if existing:
            raise HTTPException(
                status_code=409,
                detail="This subcategory code already exists under this category.",
            )

        subcategory.code = code
        subcategory.name = name

        db.commit()
        db.refresh(subcategory)

        return subcategory

    except HTTPException:
        db.rollback()
        raise

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Subcategory update violates a database constraint.",
        )


# --------------------------------------------------
# ACTIVATE / DEACTIVATE SUBCATEGORY
# --------------------------------------------------

def update_subcategory_status(
    db: Session,
    subcategory_id: int,
    data: SubcategoryStatusUpdate,
):
    try:
        subcategory = db.scalar(
            select(Subcategory)
            .where(Subcategory.id == subcategory_id)
            .with_for_update()
        )

        if subcategory is None:
            raise HTTPException(
                status_code=404,
                detail="Subcategory not found.",
            )

        # Before activation, validate parent category
        if data.is_active:
            category = db.scalar(
                select(Category)
                .where(Category.id == subcategory.category_id)
                .with_for_update()
            )

            if category is None:
                raise HTTPException(
                    status_code=404,
                    detail="Parent category not found.",
                )

            if not category.is_active:
                raise HTTPException(
                    status_code=400,
                    detail="Cannot activate a subcategory under an inactive category.",
                )

        subcategory.is_active = data.is_active

        db.commit()
        db.refresh(subcategory)

        return subcategory

    except HTTPException:
        db.rollback()
        raise

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=400,
            detail="Unable to update subcategory status.",
        )
