from sqlalchemy import (
    Column, Integer, String, Text, Date, Boolean, DateTime, CheckConstraint
)
from sqlalchemy.sql import func
from database import Base

class Experience(Base):
    __tablename__ = "experiences"
    __table_args__ = (
        CheckConstraint(
            "NOT (is_current AND end_date IS NOT NULL)",
            name="ck_experiences_current_has_no_end_date"
        ),
    )

    id = Column(Integer, primary_key=True, index=True)
    position = Column(String(150), nullable=False)
    company = Column(String(150), nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=True)
    is_current = Column(Boolean, default=False, server_default="false", nullable=False)
    employment_type = Column(String(50), nullable=True)
    work_mode = Column(String(50), nullable=True)
    description_pl = Column(Text, nullable=False)
    description_en = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now()
    )