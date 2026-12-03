
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.modules.master.master import Category, Subcategory


# --------------------------------------------------
# GET ALL CATEGORIES
# --------------------------------------------------

def get_categories(
    db: Session,
    active_only: bool = True,
):
    statement = select(Category).order_by(Category.name.asc())

    if active_only:
        statement = statement.where(
            Category.is_active.is_(True)
        )

    return db.scalars(statement).all()


# --------------------------------------------------
# GET CATEGORY BY ID
# --------------------------------------------------

def get_category_by_id(
    db: Session,
    category_id: int,
):
    category = db.get(Category, category_id)

    if category is None:
        raise HTTPException(
            status_code=404,
            detail="Category not found",
        )

    return category


# --------------------------------------------------
# CREATE CATEGORY
# --------------------------------------------------

def create_category(
    db: Session,
    data,
):
    try:
        code = data.code.strip().upper()
        name = data.name.strip()

        if not code or not name:
            raise HTTPException(
                status_code=422,
                detail="Category code and name cannot be empty",
            )

        existing = db.scalar(
            select(Category).where(
                Category.code == code
            )
        )

        if existing:
            raise HTTPException(
                status_code=409,
                detail="Category code already exists",
            )

        category = Category(
            code=code,
            name=name,
            is_active=data.is_active,
        )

        db.add(category)
        db.commit()
        db.refresh(category)

        return category

    except HTTPException:
        db.rollback()
        raise

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Category code already exists",
        )


# --------------------------------------------------
# UPDATE CATEGORY
# --------------------------------------------------

def update_category(
    db: Session,
    category_id: int,
    data,
):
    try:
        category = db.scalar(
            select(Category)
            .where(Category.id == category_id)
            .with_for_update()
        )

        if category is None:
            raise HTTPException(
                status_code=404,
                detail="Category not found",
            )

        code = data.code.strip().upper()
        name = data.name.strip()

        if not code or not name:
            raise HTTPException(
                status_code=422,
                detail="Category code and name cannot be empty",
            )

        duplicate = db.scalar(
            select(Category).where(
                Category.code == code,
                Category.id != category_id,
            )
        )

        if duplicate:
            raise HTTPException(
                status_code=409,
                detail="Category code already exists",
            )

        category.code = code
        category.name = name

        db.commit()
        db.refresh(category)

        return category

    except HTTPException:
        db.rollback()
        raise

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Category code already exists",
        )


# --------------------------------------------------
# ACTIVATE / DEACTIVATE CATEGORY
# --------------------------------------------------

def update_category_status(
    db: Session,
    category_id: int,
    is_active: bool,
):
    try:
        category = db.scalar(
            select(Category)
            .where(Category.id == category_id)
            .with_for_update()
        )

        if category is None:
            raise HTTPException(
                status_code=404,
                detail="Category not found",
            )

        # Prevent deactivation when active subcategories exist
        if not is_active:
            active_subcategory = db.scalar(
                select(Subcategory.id)
                .where(
                    Subcategory.category_id == category_id,
                    Subcategory.is_active.is_(True),
                )
                .limit(1)
            )

            if active_subcategory is not None:
                raise HTTPException(
                    status_code=400,
                    detail=(
                        "Cannot deactivate this category because "
                        "active subcategories exist. Deactivate "
                        "the subcategories first."
                    ),
                )

        category.is_active = is_active

        db.commit()
        db.refresh(category)

        return category

    except HTTPException:
        db.rollback()
        raise

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=400,
            detail="Unable to update category status",
        )
