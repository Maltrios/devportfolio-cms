from datetime import datetime, timezone
from fastapi import Depends, HTTPException, Request
from sqlalchemy.orm import Session
from database import get_db
from models.admin import AdminSession, AdminUser
from services.sessions import hash_session_token


def get_current_admin(
    request: Request,
    db: Session = Depends(get_db)
) -> AdminUser:
    token = request.cookies.get("admin_session")

    if not token:
        raise HTTPException(
            status_code=401,
            detail="Nie jesteś zalogowany."
        )

    token_hash = hash_session_token(token)

    session = db.query(AdminSession).filter(
        AdminSession.token_hash == token_hash,
        AdminSession.expires_at > datetime.now(timezone.utc)
    ).first()

    if not session:
        raise HTTPException(
            status_code=401,
            detail="Sesja wygasła lub jest nieprawidłowa."
        )

    return session.admin
