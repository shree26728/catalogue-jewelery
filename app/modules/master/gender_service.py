
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.modules.master.master import Gender

from app.modules.master.gender_schema import (
    GenderCreate,
    GenderUpdate,
    GenderStatusUpdate,
)


# --------------------------------------------------
# CREATE GENDER
# --------------------------------------------------

def create_gender(
    db: Session,
    data: GenderCreate,
):
    try:
        code = data.code.strip().upper()
        name = data.name.strip()

        if not code or not name:
            raise HTTPException(
                status_code=422,
                detail="Gender code and name cannot be empty.",
            )

        existing = db.scalar(
            select(Gender).where(Gender.code == code)
        )

        if existing:
            raise HTTPException(
                status_code=409,
                detail="Gender code already exists.",
            )

        gender = Gender(
            code=code,
            name=name,
            is_active=data.is_active,
        )

        db.add(gender)
        db.commit()
        db.refresh(gender)

        return gender

    except HTTPException:
        db.rollback()
        raise

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Gender code already exists or violates a database constraint.",
        )


# --------------------------------------------------
# GET ALL GENDERS
# --------------------------------------------------

def get_genders(
    db: Session,
    active_only: bool = True,
):
    statement = select(Gender)

    if active_only:
        statement = statement.where(
            Gender.is_active.is_(True)
        )

    statement = statement.order_by(Gender.id)

    return db.scalars(statement).all()


# --------------------------------------------------
# GET GENDER BY ID
# --------------------------------------------------

def get_gender(
    db: Session,
    gender_id: int,
):
    gender = db.get(Gender, gender_id)

    if gender is None:
        raise HTTPException(
            status_code=404,
            detail="Gender not found.",
        )

    return gender


# --------------------------------------------------
# UPDATE GENDER
# --------------------------------------------------

def update_gender(
    db: Session,
    gender_id: int,
    data: GenderUpdate,
):
    try:
        gender = db.scalar(
            select(Gender)
            .where(Gender.id == gender_id)
            .with_for_update()
        )

        if gender is None:
            raise HTTPException(
                status_code=404,
                detail="Gender not found.",
            )

        code = data.code.strip().upper()
        name = data.name.strip()

        if not code or not name:
            raise HTTPException(
                status_code=422,
                detail="Gender code and name cannot be empty.",
            )

        existing = db.scalar(
            select(Gender).where(
                Gender.code == code,
                Gender.id != gender_id,
            )
        )

        if existing:
            raise HTTPException(
                status_code=409,
                detail="Gender code already exists.",
            )

        gender.code = code
        gender.name = name

        db.commit()
        db.refresh(gender)

        return gender

    except HTTPException:
        db.rollback()
        raise

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Gender update violates a database constraint.",
        )


# --------------------------------------------------
# ACTIVATE / DEACTIVATE GENDER
# --------------------------------------------------

def update_gender_status(
    db: Session,
    gender_id: int,
    data: GenderStatusUpdate,
):
    try:
        gender = db.scalar(
            select(Gender)
            .where(Gender.id == gender_id)
            .with_for_update()
        )

        if gender is None:
            raise HTTPException(
                status_code=404,
                detail="Gender not found.",
            )

        gender.is_active = data.is_active

        db.commit()
        db.refresh(gender)

        return gender

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=400,
            detail="Unable to update gender status.",
        )
