from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from database import get_db
from dependencies.auth import get_current_admin
from models.admin import AdminUser
from models.profile import Profile
from schemas.profile import ProfileResponse
from services.uploads import (
    EXTENSIONS,
    MAX_PDF_BYTES,
    MAX_UPLOAD_BYTES,
    FileValidationError,
    delete_profile_file,
    inspect_image,
    inspect_pdf,
    store_profile_file,
)


router = APIRouter(
    prefix="/api/admin/profile",
    tags=["Admin Profile"]
)


def get_profile_or_404(db: Session) -> Profile:
    profile = db.query(Profile).first()

    if not profile:
        raise HTTPException(
            status_code=404,
            detail="Profil nie został jeszcze utworzony."
        )

    return profile


def read_upload(file: UploadFile, max_bytes: int) -> bytes:
    data = file.file.read(max_bytes + 1)

    if not data:
        raise HTTPException(status_code=422, detail="Plik jest pusty.")

    if len(data) > max_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"Plik jest za duży. Maksymalny rozmiar to "
                   f"{max_bytes // (1024 * 1024)} MB."
        )

    return data


def replace_file(
    db: Session,
    profile: Profile,
    column: str,
    new_url: str
) -> None:
    old_url = getattr(profile, column)
    setattr(profile, column, new_url)

    try:
        db.commit()
    except Exception:
        db.rollback()
        delete_profile_file(new_url)
        raise

    delete_profile_file(old_url)


def remove_file(db: Session, profile: Profile, column: str, label: str) -> None:
    old_url = getattr(profile, column)

    if not old_url:
        raise HTTPException(
            status_code=404,
            detail=f"Profil nie ma pliku: {label}."
        )

    setattr(profile, column, None)
    db.commit()
    delete_profile_file(old_url)


@router.post("/avatar", response_model=ProfileResponse)
def upload_avatar(
    file: UploadFile = File(...),
    admin: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    profile = get_profile_or_404(db)
    data = read_upload(file, MAX_UPLOAD_BYTES)

    try:
        image_format, _, _ = inspect_image(data)
    except FileValidationError as error:
        raise HTTPException(status_code=422, detail=str(error))

    new_url = store_profile_file(data, EXTENSIONS[image_format])
    replace_file(db, profile, "avatar_url", new_url)

    db.refresh(profile)
    return profile


@router.delete("/avatar", response_model=ProfileResponse)
def delete_avatar(
    admin: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    profile = get_profile_or_404(db)
    remove_file(db, profile, "avatar_url", "zdjęcie profilowe")

    db.refresh(profile)
    return profile


@router.post("/cv", response_model=ProfileResponse)
def upload_cv(
    file: UploadFile = File(...),
    admin: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    profile = get_profile_or_404(db)
    data = read_upload(file, MAX_PDF_BYTES)

    try:
        inspect_pdf(data)
    except FileValidationError as error:
        raise HTTPException(status_code=422, detail=str(error))

    new_url = store_profile_file(data, ".pdf")
    replace_file(db, profile, "cv_url", new_url)

    db.refresh(profile)
    return profile


@router.delete("/cv", response_model=ProfileResponse)
def delete_cv(
    admin: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    profile = get_profile_or_404(db)
    remove_file(db, profile, "cv_url", "CV")

    db.refresh(profile)
    return profile