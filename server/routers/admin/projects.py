from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy import func, or_
from sqlalchemy.orm import Session, selectinload

from database import get_db
from dependencies.auth import get_current_admin
from models.admin import AdminUser
from models.project import Project
from schemas.project import (
    ProjectCreate,
    ProjectUpdate,
    ProjectResponse,
    ProjectListResponse,
    ProjectCounts,
)
from services.activity import log_activity
from services.helpers import escape_like, join_labels
from services.skills import get_or_create_skills
from services.slugs import unique_project_slug
from services.uploads import delete_project_image

router = APIRouter(
    prefix="/api/admin/projects",
    tags=["Admin Projects"]
)

FIELD_LABELS = {
    "title_pl": "tytuł",
    "title_en": "tytuł (EN)",
    "description_pl": "opis",
    "description_en": "opis (EN)",
    "image_url": "miniaturę",
    "github_url": "repozytorium",
    "demo_url": "link do projektu",
    "is_published": "status publikacji",
    "technologies": "technologie",
}





def get_project_or_404(db: Session, project_id: int) -> Project:
    project = (
        db.query(Project)
        .options(selectinload(Project.skills))
        .filter(Project.id == project_id)
        .first()
    )

    if not project:
        raise HTTPException(
            status_code=404,
            detail="Projekt nie został znaleziony."
        )

    return project


@router.get("", response_model=ProjectListResponse)
def list_projects(
    status: Literal["all", "published", "draft"] = "all",
    search: Optional[str] = Query(default=None, max_length=100),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=50),
    admin: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    base_query = db.query(Project)

    if search and search.strip():
        pattern = f"%{escape_like(search.strip())}%"
        base_query = base_query.filter(
            or_(
                Project.title_pl.ilike(pattern, escape="\\"),
                Project.title_en.ilike(pattern, escape="\\"),
            )
        )

    counts = ProjectCounts(
        all=base_query.count(),
        published=base_query.filter(Project.is_published.is_(True)).count(),
        draft=base_query.filter(Project.is_published.is_(False)).count(),
    )

    query = base_query
    if status == "published":
        query = query.filter(Project.is_published.is_(True))
    elif status == "draft":
        query = query.filter(Project.is_published.is_(False))

    total = {
        "all": counts.all,
        "published": counts.published,
        "draft": counts.draft,
    }[status]

    items = (
        query
        .options(selectinload(Project.skills))
        .order_by(Project.updated_at.desc(), Project.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    return ProjectListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        counts=counts,
    )


@router.get("/{project_id}", response_model=ProjectResponse)
def get_project(
    project_id: int,
    admin: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    return get_project_or_404(db, project_id)


@router.post("", response_model=ProjectResponse, status_code=201)
def create_project(
    data: ProjectCreate,
    admin: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    project = Project(
        slug=unique_project_slug(db, data.title_pl),
        **data.model_dump(exclude={"technologies"})
    )
    project.skills = get_or_create_skills(db, data.technologies)

    db.add(project)
    db.flush()

    log_activity(
        db,
        entity_type="project",
        entity_id=project.id,
        entity_title=project.title_pl,
        action="created",
        description="Dodano projekt"
    )

    db.commit()
    db.refresh(project)

    return project


@router.put("/{project_id}", response_model=ProjectResponse)
def update_project(
    project_id: int,
    data: ProjectUpdate,
    admin: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    project = get_project_or_404(db, project_id)

    update_data = data.model_dump(exclude_unset=True)

    for required in ("title_pl", "description_pl", "technologies", "is_published"):
        if required in update_data and update_data[required] is None:
            raise HTTPException(
                status_code=422,
                detail=f"Pole {required} nie może być puste."
            )

    technologies = update_data.pop("technologies", None)
    changed: list[str] = []

    for field, value in update_data.items():
        if getattr(project, field) != value:
            setattr(project, field, value)
            changed.append(field)

    if technologies is not None:
        current = {name.lower() for name in project.technologies}
        if {name.lower() for name in technologies} != current:
            project.skills = get_or_create_skills(db, technologies)
            changed.append("technologies")

    if changed:
        project.updated_at = func.now()

        log_activity(
            db,
            entity_type="project",
            entity_id=project.id,
            entity_title=project.title_pl,
            action="updated",
            description="Zaktualizowano " + join_labels(
                [FIELD_LABELS[field] for field in changed]
            )
        )

    db.commit()
    db.refresh(project)

    return project


@router.delete("/{project_id}", status_code=204)
def delete_project(
    project_id: int,
    admin: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    project = get_project_or_404(db, project_id)
    image_url = project.image_url

    log_activity(
        db,
        entity_type="project",
        entity_id=project.id,
        entity_title=project.title_pl,
        action="deleted",
        description="Usunięto projekt"
    )

    db.delete(project)
    db.commit()

    delete_project_image(image_url)

    return Response(status_code=204)