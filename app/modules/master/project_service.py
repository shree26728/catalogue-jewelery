
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.modules.master.master import Project
from app.modules.master.project_schema import (
    ProjectCreate,
    ProjectUpdate,
)


def create_project(db: Session, data: ProjectCreate):
    try:
        existing = db.scalar(
            select(Project).where(Project.code == data.code)
        )

        if existing:
            raise HTTPException(
                status_code=409,
                detail="Project code already exists",
            )

        project = Project(**data.model_dump())

        db.add(project)
        db.commit()
        db.refresh(project)

        return project

    except HTTPException:
        db.rollback()
        raise

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Project code already exists",
        )


def get_projects(
    db: Session,
    active_only: bool = True,
):
    statement = select(Project).order_by(Project.id)

    if active_only:
        statement = statement.where(
            Project.is_active.is_(True)
        )

    return db.scalars(statement).all()


def get_project(db: Session, project_id: int):
    project = db.get(Project, project_id)

    if project is None:
        raise HTTPException(
            status_code=404,
            detail="Project not found",
        )

    return project


def update_project(
    db: Session,
    project_id: int,
    data: ProjectUpdate,
):
    try:
        project = db.scalar(
            select(Project)
            .where(Project.id == project_id)
            .with_for_update()
        )

        if project is None:
            raise HTTPException(
                status_code=404,
                detail="Project not found",
            )

        update_data = data.model_dump(exclude_unset=True)

        if update_data.get("code") is not None:
            existing = db.scalar(
                select(Project).where(
                    Project.code == update_data["code"],
                    Project.id != project_id,
                )
            )

            if existing:
                raise HTTPException(
                    status_code=409,
                    detail="Project code already exists",
                )

        for key, value in update_data.items():
            setattr(project, key, value)

        db.commit()
        db.refresh(project)

        return project

    except HTTPException:
        db.rollback()
        raise

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Project code already exists",
        )


def deactivate_project(db: Session, project_id: int):
    try:
        project = db.scalar(
            select(Project)
            .where(Project.id == project_id)
            .with_for_update()
        )

        if project is None:
            raise HTTPException(
                status_code=404,
                detail="Project not found",
            )

        project.is_active = False

        db.commit()
        db.refresh(project)

        return project

    except HTTPException:
        db.rollback()
        raise

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=400,
            detail="Unable to deactivate this project",
        )
