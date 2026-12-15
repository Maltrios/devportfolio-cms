import os
from datetime import datetime, timedelta, timezone
from math import ceil

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy.orm import Session

from database import get_db
from models.admin import AdminUser, AdminSession
from schemas.auth import LoginRequest, AdminResponse
from services.login_throttle import (
    clear_failures,
    record_failure,
    seconds_until_allowed,
)
from services.security import burn_password_check, verify_password

from services.sessions import create_session_token, hash_session_token
from dependencies.auth import get_current_admin


router = APIRouter(
    prefix="/api/admin/auth",
    tags=["Admin Authentication"]
)

SESSION_DURATION_DAYS = 7


@router.post("/login")
def login(
    data: LoginRequest,
    request: Request,
    response: Response,
    db: Session = Depends(get_db)
):
    ip = request.client.host if request.client else "unknown"

    retry_after = seconds_until_allowed(db, ip, data.username)

    if retry_after:
        raise HTTPException(
            status_code=429,
            detail=(
                "Zbyt wiele nieudanych prób logowania. "
                f"Spróbuj ponownie za {ceil(retry_after / 60)} min."
            ),
            headers={"Retry-After": str(retry_after)}
        )

    admin = db.query(AdminUser).filter(
        (AdminUser.username == data.username) |
        (AdminUser.email == data.username.lower())
    ).first()


    if admin:
        password_ok = verify_password(data.password, admin.password_hash)
    else:
        burn_password_check(data.password)
        password_ok = False

    if not password_ok:
        record_failure(db, ip, data.username)
        raise HTTPException(
            status_code=401,
            detail="Nieprawidłowy login lub hasło."
        )

    clear_failures(db, ip, data.username)
    token = create_session_token()

    db.query(AdminSession).filter(
        AdminSession.expires_at < datetime.now(timezone.utc)
    ).delete(synchronize_session=False)

    session = AdminSession(
        admin_user_id=admin.id,
        token_hash=hash_session_token(token),
        expires_at=datetime.now(timezone.utc) +
        timedelta(days=SESSION_DURATION_DAYS)
    )

    db.add(session)
    db.commit()

    secure_cookie = (
        os.getenv("COOKIE_SECURE", "false").lower() == "true"
    )

    response.set_cookie(
        key="admin_session",
        value=token,
        httponly=True,
        secure=secure_cookie,
        samesite="lax",
        max_age=SESSION_DURATION_DAYS * 24 * 60 * 60,
        path="/"
    )

    return {
        "message": "Zalogowano pomyślnie.",
        "admin": {
            "id": admin.id,
            "username": admin.username,
            "email": admin.email
        }
    }


@router.get("/me", response_model=AdminResponse)
def get_me(admin: AdminUser = Depends(get_current_admin)):
    return admin


@router.post("/logout")
def logout(
    request: Request,
    response: Response,
    db: Session = Depends(get_db)
):
    token = request.cookies.get("admin_session")

    if token:
        token_hash = hash_session_token(token)

        db.query(AdminSession).filter(
            AdminSession.token_hash == token_hash
        ).delete(synchronize_session=False)

        db.commit()

    response.delete_cookie(
        key="admin_session",
        path="/",
        httponly=True,
        secure=os.getenv("COOKIE_SECURE", "false").lower() == "true",
        samesite="lax"
    )

    return {"message": "Wylogowano pomyślnie."}
