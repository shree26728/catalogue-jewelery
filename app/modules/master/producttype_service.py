
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.modules.master.master import ProductType
from app.modules.master.producttype_schema import (
    ProductTypeCreate,
    ProductTypeUpdate,
)


def create_product_type(
    db: Session,
    data: ProductTypeCreate,
):
    try:
        existing = db.scalar(
            select(ProductType).where(
                ProductType.code == data.code
            )
        )

        if existing:
            raise HTTPException(
                status_code=409,
                detail="Product type code already exists",
            )

        product_type = ProductType(**data.model_dump())

        db.add(product_type)
        db.commit()
        db.refresh(product_type)

        return product_type

    except HTTPException:
        db.rollback()
        raise

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Product type code already exists",
        )


def get_product_types(
    db: Session,
    active_only: bool = True,
):
    statement = select(ProductType).order_by(ProductType.id)

    if active_only:
        statement = statement.where(
            ProductType.is_active.is_(True)
        )

    return db.scalars(statement).all()


def get_product_type(
    db: Session,
    product_type_id: int,
):
    product_type = db.get(ProductType, product_type_id)

    if product_type is None:
        raise HTTPException(
            status_code=404,
            detail="Product type not found",
        )

    return product_type


def update_product_type(
    db: Session,
    product_type_id: int,
    data: ProductTypeUpdate,
):
    try:
        product_type = db.scalar(
            select(ProductType)
            .where(ProductType.id == product_type_id)
            .with_for_update()
        )

        if product_type is None:
            raise HTTPException(
                status_code=404,
                detail="Product type not found",
            )

        update_data = data.model_dump(exclude_unset=True)

        if update_data.get("code") is not None:
            existing = db.scalar(
                select(ProductType).where(
                    ProductType.code == update_data["code"],
                    ProductType.id != product_type_id,
                )
            )

            if existing:
                raise HTTPException(
                    status_code=409,
                    detail="Product type code already exists",
                )

        for key, value in update_data.items():
            setattr(product_type, key, value)

        db.commit()
        db.refresh(product_type)

        return product_type

    except HTTPException:
        db.rollback()
        raise

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Product type code already exists",
        )


def deactivate_product_type(
    db: Session,
    product_type_id: int,
):
    try:
        product_type = db.scalar(
            select(ProductType)
            .where(ProductType.id == product_type_id)
            .with_for_update()
        )

        if product_type is None:
            raise HTTPException(
                status_code=404,
                detail="Product type not found",
            )

        product_type.is_active = False

        db.commit()
        db.refresh(product_type)

        return product_type

    except HTTPException:
        db.rollback()
        raise

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=400,
            detail="Unable to deactivate this product type",
        )
