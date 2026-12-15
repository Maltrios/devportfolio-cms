from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

class _ProfileValidators(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    @field_validator(
        "location", "phone", "headline_pl", "bio_pl", "headline_en", "bio_en",
        mode="before", check_fields=False
    )
    @classmethod
    def blank_to_none(cls, value):
        if isinstance(value, str) and not value.strip():
            return None
        return value

class ProfileBase(_ProfileValidators):
    full_name: str =  Field(min_length=1, max_length=150)
    location: Optional[str] = Field(default=None, max_length=150)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(default=None, max_length=50)

    headline_pl: Optional[str] = Field(default=None, max_length=255)
    bio_pl: Optional[str] = None

    headline_en: Optional[str] = Field(default=None, max_length=255)
    bio_en: Optional[str] = None


class ProfileCreate(ProfileBase):
    pass

class ProfileUpdate(_ProfileValidators):
    full_name: Optional[str] = Field(default=None, min_length=1, max_length=150)
    location: Optional[str] = Field(default=None, max_length=150)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(default=None, max_length=50)

    headline_pl: Optional[str] = Field(default=None, max_length=255)
    bio_pl: Optional[str] = None

    headline_en: Optional[str] = Field(default=None, max_length=255)
    bio_en: Optional[str] = None

class ProfileResponse(ProfileBase):
    id: int
    avatar_url: Optional[str] = None
    cv_url: Optional[str] = None
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)