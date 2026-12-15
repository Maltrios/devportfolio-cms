from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, selectinload

from database import get_db
from models.certificate import Certificate
from models.experience import Experience
from models.profile import Profile
from models.project import Project
from models.social_link import SocialLink
from schemas.public import (
    PublicCertificate,
    PublicExperience,
    PublicPortfolio,
    PublicProfile,
    PublicProject,
    PublicSocialLink,
    safe_url,
)


router = APIRouter(
    prefix="/api/public",
    tags=["Public"]
)

Language = Literal["pl", "en"]


def pick(lang: str, pl: Optional[str], en: Optional[str]) -> Optional[str]:
    if lang == "en" and en and en.strip():
        return en
    return pl


def load_profile(db: Session, lang: str) -> Optional[PublicProfile]:
    profile = db.query(Profile).first()
    if not profile:
        return None

    links = (
        db.query(SocialLink)
        .filter(SocialLink.is_visible.is_(True))
        .order_by(SocialLink.sort_order, SocialLink.id)
        .all()
    )

    return PublicProfile(
        full_name=profile.full_name,
        headline=pick(lang, profile.headline_pl, profile.headline_en),
        bio=pick(lang, profile.bio_pl, profile.bio_en),
        location=profile.location,
        email=profile.email,
        avatar_url=profile.avatar_url,
        cv_url=profile.cv_url,
        social_links=[
            PublicSocialLink(platform=link.platform, url=safe_url(link.url))
            for link in links
            if safe_url(link.url)
        ],
    )


def to_public_project(project: Project, lang: str) -> PublicProject:
    return PublicProject(
        slug=project.slug,
        title=pick(lang, project.title_pl, project.title_en),
        description=pick(lang, project.description_pl, project.description_en),
        image_url=project.image_url,
        image_width=project.image_width,
        image_height=project.image_height,
        technologies=project.technologies,
        github_url=project.github_url,
        demo_url=project.demo_url,
    )


def load_projects(db: Session, lang: str, limit: int) -> list[PublicProject]:
    projects = (
        db.query(Project)
        .options(selectinload(Project.skills))
        .filter(Project.is_published.is_(True))
        .order_by(
            Project.sort_order,
            Project.created_at.desc(),
            Project.id.desc()
        )
        .limit(limit)
        .all()
    )
    return [to_public_project(project, lang) for project in projects]


def load_certificates(db: Session) -> list[PublicCertificate]:
    certificates = (
        db.query(Certificate)
        .order_by(Certificate.obtained_at.desc(), Certificate.id.desc())
        .all()
    )
    return [
        PublicCertificate(
            name=certificate.name,
            issuer=certificate.issuer,
            obtained_at=certificate.obtained_at,
            credential_url=certificate.credential_url,
            credential_id=certificate.credential_id,
        )
        for certificate in certificates
    ]


def load_experience(db: Session, lang: str) -> list[PublicExperience]:
    experiences = (
        db.query(Experience)
        .order_by(
            Experience.is_current.desc(),
            Experience.start_date.desc(),
            Experience.id.desc()
        )
        .all()
    )
    return [
        PublicExperience(
            position=experience.position,
            company=experience.company,
            start_date=experience.start_date,
            end_date=experience.end_date,
            is_current=experience.is_current,
            employment_type=experience.employment_type,
            work_mode=experience.work_mode,
            description=pick(
                lang, experience.description_pl, experience.description_en
            ),
        )
        for experience in experiences
    ]


@router.get("/portfolio", response_model=PublicPortfolio)
def get_portfolio(
    lang: Language = "pl",
    db: Session = Depends(get_db)
):
    return PublicPortfolio(
        language=lang,
        profile=load_profile(db, lang),
        projects=load_projects(db, lang, limit=100),
        certificates=load_certificates(db),
        experience=load_experience(db, lang),
    )


@router.get("/profile", response_model=PublicProfile)
def get_public_profile(
    lang: Language = "pl",
    db: Session = Depends(get_db)
):
    profile = load_profile(db, lang)

    if profile is None:
        raise HTTPException(
            status_code=404,
            detail="Profil nie został jeszcze utworzony."
        )

    return profile


@router.get("/projects", response_model=list[PublicProject])
def list_public_projects(
    lang: Language = "pl",
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db)
):
    return load_projects(db, lang, limit)


@router.get("/projects/{slug}", response_model=PublicProject)
def get_public_project(
    slug: str,
    lang: Language = "pl",
    db: Session = Depends(get_db)
):
    project = (
        db.query(Project)
        .options(selectinload(Project.skills))
        .filter(Project.slug == slug, Project.is_published.is_(True))
        .first()
    )

    if not project:
        raise HTTPException(
            status_code=404,
            detail="Projekt nie został znaleziony."
        )

    return to_public_project(project, lang)


@router.get("/certificates", response_model=list[PublicCertificate])
def list_public_certificates(db: Session = Depends(get_db)):
    return load_certificates(db)


@router.get("/experience", response_model=list[PublicExperience])
def list_public_experience(
    lang: Language = "pl",
    db: Session = Depends(get_db)
):
    return load_experience(db, lang)