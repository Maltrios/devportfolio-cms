from sqlalchemy import Column, DateTime, Index, Integer, String
from sqlalchemy.sql import func

from database import Base


class LoginAttempt(Base):
    __tablename__ = "login_attempts"
    __table_args__ = (
        Index("ix_login_attempts_ip_created_at", "ip", "created_at"),
        Index(
            "ix_login_attempts_ip_username_created_at",
            "ip", "username", "created_at"
        ),
    )

    id = Column(Integer, primary_key=True)
    ip = Column(String(45), nullable=False)
    username = Column(String(255), nullable=False)
    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )