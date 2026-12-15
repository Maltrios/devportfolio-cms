from collections import defaultdict
from fastapi import APIRouter, Depends, Query
from sqlalchemy import func
from sqlalchemy.orm import Session
from database import get_db
from dependencies.auth import get_current_admin
from models.activity_log import ActivityLog
from models.admin import AdminUser
from models.certificate import Certificate
from models.experience import Experience
from models.project import Project
from schemas.overview import (
    OverviewResponse,
    ProjectsOverview,
    CertificatesOverview,
    ExperienceOverview,
    RecentChange,
)

router = APIRouter(
    prefix="/api/admin/overview",
    tags=["Admin Overview"]
)

ENTITY_MODELS = {
    "project": Project,
    "certificate": Certificate,
    "experience": Experience,
}

@router.get("", response_model=OverviewResponse)
def get_overview(
    limit: int = Query(default=5, ge=1, le=20),
    admin: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    projects_total, projects_published = db.query(
        func.count(Project.id),
        func.count(Project.id).filter(Project.is_published.is_(True)),
    ).one()

    certificates_total = db.query(func.count(Certificate.id)).scalar()

    experience_total, experience_current = db.query(
        func.count(Experience.id),
        func.count(Experience.id).filter(Experience.is_current.is_(True)),
    ).one()

    logs = (
        db.query(ActivityLog)
        .order_by(ActivityLog.created_at.desc(), ActivityLog.id.desc())
        .limit(limit)
        .all()
    )


    ids_by_type: dict[str, set[int]] = defaultdict(set)
    for log in logs:
        if log.action != "deleted" and log.entity_id is not None:
            ids_by_type[log.entity_type].add(log.entity_id)

    existing: dict[str, set[int]] = {}
    for entity_type, ids in ids_by_type.items():
        model = ENTITY_MODELS.get(entity_type)
        if model is not None:
            existing[entity_type] = {
                row[0]
                for row in db.query(model.id).filter(model.id.in_(ids)).all()
            }

    recent_changes = [
        RecentChange(
            id=log.id,
            entity_type=log.entity_type,
            entity_id=log.entity_id,
            entity_title=log.entity_title,
            action=log.action,
            description=log.description,
            created_at=log.created_at,
            can_edit=(
                log.action != "deleted"
                and log.entity_id in existing.get(log.entity_type, set())
            ),
        )
        for log in logs
    ]

    return OverviewResponse(
        projects=ProjectsOverview(
            total=projects_total,
            published=projects_published,
            draft=projects_total - projects_published,
        ),
        certificates=CertificatesOverview(total=certificates_total),
        experience=ExperienceOverview(
            total=experience_total,
            current=experience_current,
        ),
        recent_changes=recent_changes,
        last_change_at=recent_changes[0].created_at if recent_changes else None,
    )