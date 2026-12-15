from datetime import date
from typing import Annotated, Optional

from pydantic import AfterValidator, BaseModel


def safe_url(value: Optional[str]) -> Optional[str]:
    if not value:
        return None
    value = value.strip()
    if value.lower().startswith(("http://", "https://")) \
            or value.startswith("/uploads/"):
        return value
    return None


SafeUrl = Annotated[Optional[str], AfterValidator(safe_url)]


class PublicSocialLink(BaseModel):
    platform: str
    url: str


class PublicProfile(BaseModel):
    full_name: str
    headline: Optional[str] = None
    bio: Optional[str] = None
    location: Optional[str] = None
    email: Optional[str] = None
    avatar_url: SafeUrl = None
    cv_url: SafeUrl = None
    social_links: list[PublicSocialLink]


class PublicProject(BaseModel):
    slug: str
    title: str
    description: str
    image_url: SafeUrl = None
    image_width: Optional[int] = None
    image_height: Optional[int] = None
    technologies: list[str]
    github_url: SafeUrl = None
    demo_url: SafeUrl = None


class PublicCertificate(BaseModel):
    name: str
    issuer: str
    obtained_at: date
    credential_url: SafeUrl = None
    credential_id: Optional[str] = None


class PublicExperience(BaseModel):
    position: str
    company: str
    start_date: date
    end_date: Optional[date] = None
    is_current: bool
    employment_type: Optional[str] = None
    work_mode: Optional[str] = None
    description: str


class PublicPortfolio(BaseModel):
    language: str
    profile: Optional[PublicProfile] = None
    projects: list[PublicProject]
    certificates: list[PublicCertificate]
    experience: list[PublicExperience]