from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import func
from sqlalchemy.orm import Session

from database import get_db
from dependencies.auth import get_current_admin
from models.admin import AdminUser
from models.social_link import SocialLink
from schemas.social_link import (
    SocialLinkCreate,
    SocialLinkUpdate,
    SocialLinkResponse,
)


router = APIRouter(
    prefix="/api/admin/social-links",
    tags=["Admin Social Links"]
)


def get_link_or_404(db: Session, link_id: int) -> SocialLink:
    link = db.query(SocialLink).filter(SocialLink.id == link_id).first()

    if not link:
        raise HTTPException(
            status_code=404,
            detail="Link nie został znaleziony."
        )

    return link


@router.get("", response_model=list[SocialLinkResponse])
def list_links(
    admin: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    return (
        db.query(SocialLink)
        .order_by(SocialLink.sort_order, SocialLink.id)
        .all()
    )


@router.post("", response_model=SocialLinkResponse, status_code=201)
def create_link(
    data: SocialLinkCreate,
    admin: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    values = data.model_dump()

    if values["sort_order"] is None:
        highest = db.query(func.max(SocialLink.sort_order)).scalar()
        values["sort_order"] = 0 if highest is None else highest + 1

    link = SocialLink(**values)

    db.add(link)
    db.commit()
    db.refresh(link)

    return link


@router.put("/{link_id}", response_model=SocialLinkResponse)
def update_link(
    link_id: int,
    data: SocialLinkUpdate,
    admin: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    link = get_link_or_404(db, link_id)

    update_data = data.model_dump(exclude_unset=True)

    for required in ("platform", "url", "is_visible", "sort_order"):
        if required in update_data and update_data[required] is None:
            raise HTTPException(
                status_code=422,
                detail=f"Pole {required} nie może być puste."
            )

    for field, value in update_data.items():
        setattr(link, field, value)

    db.commit()
    db.refresh(link)

    return link


@router.delete("/{link_id}", status_code=204)
def delete_link(
    link_id: int,
    admin: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    link = get_link_or_404(db, link_id)

    db.delete(link)
    db.commit()

    return Response(status_code=204)