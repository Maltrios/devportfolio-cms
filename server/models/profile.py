from sqlalchemy import Column, Integer, String, Text, DateTime
from sqlalchemy.sql import func
from database import Base

class Profile(Base):
    __tablename__ = "profile"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(150), nullable=False)

    location = Column(String(150), nullable=True)
    email = Column(String(255), nullable=True)
    phone = Column(String(50), nullable=True)
    avatar_url = Column(String(500), nullable=True)
    cv_url = Column(String(500), nullable=True)

    # Polski
    headline_pl = Column(String(255), nullable=True)
    bio_pl = Column(Text, nullable=True)

    # Angielski
    headline_en = Column(String(255), nullable=True)
    bio_en = Column(Text, nullable=True)

    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now()
    )