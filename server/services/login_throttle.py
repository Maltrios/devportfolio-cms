from datetime import datetime, timedelta, timezone
from math import ceil

from sqlalchemy.orm import Session

from models.login_attempt import LoginAttempt

WINDOW = timedelta(minutes=15)
MAX_FAILURES_PER_ACCOUNT = 5
MAX_FAILURES_PER_IP = 20

RETENTION = timedelta(days=1)


def normalize_username(username: str) -> str:
    return username.strip().lower()[:255]


def _seconds_blocked(db: Session, filters: list, limit: int, now: datetime) -> int:
    recent = (
        db.query(LoginAttempt.created_at)
        .filter(*filters, LoginAttempt.created_at > now - WINDOW)
        .order_by(LoginAttempt.created_at.desc())
        .limit(limit)
        .all()
    )

    if len(recent) < limit:
        return 0

    oldest_counted = recent[-1][0]
    return max(1, ceil((oldest_counted + WINDOW - now).total_seconds()))


def seconds_until_allowed(db: Session, ip: str, username: str) -> int:
    now = datetime.now(timezone.utc)
    user = normalize_username(username)

    return max(
        _seconds_blocked(
            db,
            [LoginAttempt.ip == ip, LoginAttempt.username == user],
            MAX_FAILURES_PER_ACCOUNT,
            now,
        ),
        _seconds_blocked(
            db,
            [LoginAttempt.ip == ip],
            MAX_FAILURES_PER_IP,
            now,
        ),
    )


def record_failure(db: Session, ip: str, username: str) -> None:
    db.query(LoginAttempt).filter(
        LoginAttempt.created_at < datetime.now(timezone.utc) - RETENTION
    ).delete(synchronize_session=False)

    db.add(LoginAttempt(ip=ip, username=normalize_username(username)))
    db.commit()


def clear_failures(db: Session, ip: str, username: str) -> None:
    db.query(LoginAttempt).filter(
        LoginAttempt.ip == ip,
        LoginAttempt.username == normalize_username(username),
    ).delete(synchronize_session=False)
    db.commit()