
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from database import get_db
from models.admin import AdminUser
from models.profile import Profile
from schemas.profile import (
    ProfileCreate,
    ProfileUpdate,
    ProfileResponse
)
from dependencies.auth import get_current_admin


router = APIRouter(
    prefix="/api/admin/profile",
    tags=["Admin Profile"]
)


@router.get("/", response_model=ProfileResponse)
def get_profile(
    admin: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    profile = db.query(Profile).first()

    if not profile:
        raise HTTPException(
            status_code=404,
            detail="Profil nie został jeszcze utworzony."
        )

    return profile


@router.post("/", response_model=ProfileResponse, status_code=201)
def create_profile(
    data: ProfileCreate,
    admin: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    existing_profile = db.query(Profile).first()

    if existing_profile:
        raise HTTPException(
            status_code=409,
            detail="Profil już istnieje."
        )

    profile = Profile(**data.model_dump())

    db.add(profile)
    db.commit()
    db.refresh(profile)

    return profile


@router.put("/", response_model=ProfileResponse)
def update_profile(
    data: ProfileUpdate,
    admin: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    profile = db.query(Profile).first()

    if not profile:
        raise HTTPException(
            status_code=404,
            detail="Profil nie został jeszcze utworzony."
        )

    update_data = data.model_dump(exclude_unset=True)

    if "full_name" in update_data and update_data["full_name"] is None:
        raise HTTPException(
            status_code=422,
            detail="Imię i nazwisko nie mogą być puste."
        )

    for field, value in update_data.items():
        setattr(profile, field, value)

    db.commit()
    db.refresh(profile)

    return profile
