
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database.session import get_db

from app.modules.master.project_schema import (
    ProjectCreate,
    ProjectUpdate,
    ProjectResponse,
)

from app.modules.master import project_service

from app.modules.users.dependencies import require_roles
from app.modules.users.models import User


router = APIRouter(
    prefix="/api/masters/projects",
    tags=["Project Master"],
)


# CREATE PROJECT - OWNER ONLY
@router.post(
    "/",
    response_model=ProjectResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_project(
    data: ProjectCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("OWNER")),
):
    return project_service.create_project(db, data)


# GET ALL PROJECTS - ALL APPROVED ROLES
@router.get(
    "/",
    response_model=list[ProjectResponse],
)
def get_projects(
    active_only: bool = Query(default=True),
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles("OWNER", "SHOP_ADMIN", "STAFF")
    ),
):
    return project_service.get_projects(
        db,
        active_only=active_only,
    )


# GET PROJECT BY ID - ALL APPROVED ROLES
@router.get(
    "/{project_id}",
    response_model=ProjectResponse,
)
def get_project(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(
        require_roles("OWNER", "SHOP_ADMIN", "STAFF")
    ),
):
    return project_service.get_project(db, project_id)


# UPDATE PROJECT - OWNER ONLY
@router.put(
    "/{project_id}",
    response_model=ProjectResponse,
)
def update_project(
    project_id: int,
    data: ProjectUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("OWNER")),
):
    return project_service.update_project(
        db,
        project_id,
        data,
    )


# DEACTIVATE PROJECT - OWNER ONLY
@router.patch(
    "/{project_id}/deactivate",
    response_model=ProjectResponse,
)
def deactivate_project(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("OWNER")),
):
    return project_service.deactivate_project(
        db,
        project_id,
    )
