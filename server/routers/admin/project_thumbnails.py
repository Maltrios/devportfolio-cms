from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from database import get_db
from dependencies.auth import get_current_admin
from models.admin import AdminUser
from routers.admin.projects import get_project_or_404
from schemas.project import ProjectResponse
from services.activity import log_activity
from services.uploads import (
    MAX_UPLOAD_BYTES,
    ImageValidationError,
    delete_project_image,
    display_filename,
    inspect_image,
    store_project_image,
)


router = APIRouter(
    prefix="/api/admin/projects",
    tags=["Admin Projects"]
)


@router.post("/{project_id}/thumbnail", response_model=ProjectResponse)
def upload_thumbnail(
    project_id: int,
    file: UploadFile = File(...),
    admin: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    project = get_project_or_404(db, project_id)

    data = file.file.read(MAX_UPLOAD_BYTES + 1)

    if not data:
        raise HTTPException(status_code=422, detail="Plik jest pusty.")

    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=413,
            detail="Plik jest za duży. Maksymalny rozmiar to 5 MB."
        )

    try:
        image_format, width, height = inspect_image(data)
    except ImageValidationError as error:
        raise HTTPException(status_code=422, detail=str(error))

    old_url = project.image_url
    new_url = store_project_image(data, image_format)

    project.image_url = new_url
    project.image_filename = display_filename(file.filename, image_format)
    project.image_width = width
    project.image_height = height
    project.image_size = len(data)

    log_activity(
        db,
        entity_type="project",
        entity_id=project.id,
        entity_title=project.title_pl,
        action="updated",
        description="Zaktualizowano miniaturę"
    )

    try:
        db.commit()
    except Exception:
        db.rollback()
        delete_project_image(new_url)
        raise

    delete_project_image(old_url)

    db.refresh(project)
    return project


@router.delete("/{project_id}/thumbnail", response_model=ProjectResponse)
def delete_thumbnail(
    project_id: int,
    admin: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    project = get_project_or_404(db, project_id)

    if not project.image_url:
        raise HTTPException(
            status_code=404,
            detail="Projekt nie ma miniatury."
        )

    old_url = project.image_url

    project.image_url = None
    project.image_filename = None
    project.image_width = None
    project.image_height = None
    project.image_size = None

    log_activity(
        db,
        entity_type="project",
        entity_id=project.id,
        entity_title=project.title_pl,
        action="updated",
        description="Usunięto miniaturę"
    )

    db.commit()
    delete_project_image(old_url)

    db.refresh(project)
    return project