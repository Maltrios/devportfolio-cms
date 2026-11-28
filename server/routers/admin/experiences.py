from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy import or_
from sqlalchemy.orm import Session

from database import get_db
from dependencies.auth import get_current_admin
from models.admin import AdminUser
from models.experience import Experience
from schemas.experience import (
    ExperienceCreate,
    ExperienceUpdate,
    ExperienceResponse,
    ExperienceListResponse,
    ExperienceCounts,
    check_experience_dates,
)
from services.activity import log_activity
from services.helpers import escape_like, join_labels


router = APIRouter(
    prefix="/api/admin/experiences",
    tags=["Admin Experience"]
)

FIELD_LABELS = {
    "position": "stanowisko",
    "company": "firmę",
    "start_date": "datę rozpoczęcia",
    "end_date": "datę zakończenia",
    "is_current": "status stanowiska",
    "employment_type": "formę współpracy",
    "work_mode": "tryb pracy",
    "description_pl": "zakres obowiązków",
    "description_en": "zakres obowiązków (EN)",
}


def entity_title(experience: Experience) -> str:
    return f"{experience.position} — {experience.company}"


def get_experience_or_404(db: Session, experience_id: int) -> Experience:
    experience = db.query(Experience).filter(
        Experience.id == experience_id
    ).first()

    if not experience:
        raise HTTPException(
            status_code=404,
            detail="Wpis doświadczenia nie został znaleziony."
        )

    return experience


@router.get("", response_model=ExperienceListResponse)
def list_experiences(
    status: Literal["all", "current", "finished"] = "all",
    search: Optional[str] = Query(default=None, max_length=100),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=50),
    admin: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    base_query = db.query(Experience)

    if search and search.strip():
        pattern = f"%{escape_like(search.strip())}%"
        base_query = base_query.filter(
            or_(
                Experience.position.ilike(pattern, escape="\\"),
                Experience.company.ilike(pattern, escape="\\"),
            )
        )

    counts = ExperienceCounts(
        all=base_query.count(),
        current=base_query.filter(Experience.is_current.is_(True)).count(),
        finished=base_query.filter(Experience.is_current.is_(False)).count(),
    )

    query = base_query
    if status == "current":
        query = query.filter(Experience.is_current.is_(True))
    elif status == "finished":
        query = query.filter(Experience.is_current.is_(False))

    total = {
        "all": counts.all,
        "current": counts.current,
        "finished": counts.finished,
    }[status]

    items = (
        query
        .order_by(
            Experience.is_current.desc(),
            Experience.start_date.desc(),
            Experience.id.desc()
        )
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    return ExperienceListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        counts=counts,
    )


@router.get("/{experience_id}", response_model=ExperienceResponse)
def get_experience(
    experience_id: int,
    admin: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    return get_experience_or_404(db, experience_id)


@router.post("", response_model=ExperienceResponse, status_code=201)
def create_experience(
    data: ExperienceCreate,
    admin: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    experience = Experience(**data.model_dump())

    db.add(experience)
    db.flush()

    log_activity(
        db,
        entity_type="experience",
        entity_id=experience.id,
        entity_title=entity_title(experience),
        action="created",
        description="Dodano doświadczenie"
    )

    db.commit()
    db.refresh(experience)

    return experience


@router.put("/{experience_id}", response_model=ExperienceResponse)
def update_experience(
    experience_id: int,
    data: ExperienceUpdate,
    admin: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    experience = get_experience_or_404(db, experience_id)

    update_data = data.model_dump(exclude_unset=True)

    for required in (
        "position", "company", "start_date", "is_current", "description_pl"
    ):
        if required in update_data and update_data[required] is None:
            raise HTTPException(
                status_code=422,
                detail=f"Pole {required} nie może być puste."
            )


    if update_data.get("is_current") is True and "end_date" not in update_data:
        update_data["end_date"] = None


    try:
        check_experience_dates(
            update_data.get("start_date", experience.start_date),
            update_data.get("end_date", experience.end_date),
            update_data.get("is_current", experience.is_current),
        )
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error))

    changed: list[str] = []

    for field, value in update_data.items():
        if getattr(experience, field) != value:
            setattr(experience, field, value)
            changed.append(field)

    if changed:
        log_activity(
            db,
            entity_type="experience",
            entity_id=experience.id,
            entity_title=entity_title(experience),
            action="updated",
            description="Zaktualizowano " + join_labels(
                [FIELD_LABELS[field] for field in changed]
            )
        )

    db.commit()
    db.refresh(experience)

    return experience


@router.delete("/{experience_id}", status_code=204)
def delete_experience(
    experience_id: int,
    admin: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    experience = get_experience_or_404(db, experience_id)

    log_activity(
        db,
        entity_type="experience",
        entity_id=experience.id,
        entity_title=entity_title(experience),
        action="deleted",
        description="Usunięto doświadczenie"
    )

    db.delete(experience)
    db.commit()

    return Response(status_code=204)