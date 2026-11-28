from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy import func, or_
from sqlalchemy.orm import Session

from database import get_db
from dependencies.auth import get_current_admin
from models.admin import AdminUser
from models.certificate import Certificate
from schemas.certificate import (
    CertificateCreate,
    CertificateUpdate,
    CertificateResponse,
    CertificateListResponse,
    IssuerCount,
)
from services.activity import log_activity
from services.helpers import escape_like, join_labels


router = APIRouter(
    prefix="/api/admin/certificates",
    tags=["Admin Certificates"]
)

FIELD_LABELS = {
    "name": "nazwę",
    "issuer": "wystawcę",
    "obtained_at": "datę uzyskania",
    "credential_url": "link do certyfikatu",
    "credential_id": "identyfikator poświadczenia",
}


def get_certificate_or_404(db: Session, certificate_id: int) -> Certificate:
    certificate = db.query(Certificate).filter(
        Certificate.id == certificate_id
    ).first()

    if not certificate:
        raise HTTPException(
            status_code=404,
            detail="Certyfikat nie został znaleziony."
        )

    return certificate


@router.get("", response_model=CertificateListResponse)
def list_certificates(
    issuer: Optional[str] = Query(default=None, max_length=150),
    search: Optional[str] = Query(default=None, max_length=100),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=50),
    admin: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    base_query = db.query(Certificate)

    if search and search.strip():
        pattern = f"%{escape_like(search.strip())}%"
        base_query = base_query.filter(
            or_(
                Certificate.name.ilike(pattern, escape="\\"),
                Certificate.issuer.ilike(pattern, escape="\\"),
            )
        )

    all_count = base_query.count()

    issuer_rows = (
        base_query
        .with_entities(Certificate.issuer, func.count(Certificate.id))
        .group_by(Certificate.issuer)
        .order_by(func.count(Certificate.id).desc(), Certificate.issuer)
        .all()
    )
    issuers = [
        IssuerCount(issuer=name, count=count) for name, count in issuer_rows
    ]

    query = base_query
    if issuer:
        query = query.filter(Certificate.issuer == issuer)

    total = query.count()

    items = (
        query
        .order_by(Certificate.obtained_at.desc(), Certificate.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    return CertificateListResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        all_count=all_count,
        issuers=issuers,
    )


@router.get("/{certificate_id}", response_model=CertificateResponse)
def get_certificate(
    certificate_id: int,
    admin: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    return get_certificate_or_404(db, certificate_id)


@router.post("", response_model=CertificateResponse, status_code=201)
def create_certificate(
    data: CertificateCreate,
    admin: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    certificate = Certificate(**data.model_dump())

    db.add(certificate)
    db.flush()

    log_activity(
        db,
        entity_type="certificate",
        entity_id=certificate.id,
        entity_title=certificate.name,
        action="created",
        description="Dodano certyfikat do portfolio"
    )

    db.commit()
    db.refresh(certificate)

    return certificate


@router.put("/{certificate_id}", response_model=CertificateResponse)
def update_certificate(
    certificate_id: int,
    data: CertificateUpdate,
    admin: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    certificate = get_certificate_or_404(db, certificate_id)

    update_data = data.model_dump(exclude_unset=True)

    for required in ("name", "issuer", "obtained_at", "credential_url"):
        if required in update_data and update_data[required] is None:
            raise HTTPException(
                status_code=422,
                detail=f"Pole {required} nie może być puste."
            )

    changed: list[str] = []

    for field, value in update_data.items():
        if getattr(certificate, field) != value:
            setattr(certificate, field, value)
            changed.append(field)

    if changed:
        log_activity(
            db,
            entity_type="certificate",
            entity_id=certificate.id,
            entity_title=certificate.name,
            action="updated",
            description="Zaktualizowano " + join_labels(
                [FIELD_LABELS[field] for field in changed]
            )
        )

    db.commit()
    db.refresh(certificate)

    return certificate


@router.delete("/{certificate_id}", status_code=204)
def delete_certificate(
    certificate_id: int,
    admin: AdminUser = Depends(get_current_admin),
    db: Session = Depends(get_db)
):
    certificate = get_certificate_or_404(db, certificate_id)

    log_activity(
        db,
        entity_type="certificate",
        entity_id=certificate.id,
        entity_title=certificate.name,
        action="deleted",
        description="Usunięto certyfikat"
    )

    db.delete(certificate)
    db.commit()

    return Response(status_code=204)