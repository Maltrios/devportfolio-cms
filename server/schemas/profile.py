from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, EmailStr

class ProfileBase(BaseModel):
    full_name: str
    location: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    avatar_url: Optional[str] = None
    cv_url: Optional[str] = None

    headline_pl: Optional[str] = None
    bio_pl: Optional[str] = None

    headline_en: Optional[str] = None
    bio_en: Optional[str] = None


class ProfileCreate(ProfileBase):
    pass

class ProfileUpdate(BaseModel):
    full_name: Optional[str] = None
    location: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    avatar_url: Optional[str] = None
    cv_url: Optional[str] = None

    headline_pl: Optional[str] = None
    bio_pl: Optional[str] = None

    headline_en: Optional[str] = None
    bio_en: Optional[str] = None

class ProfileResponse(ProfileBase):
    id: int
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)