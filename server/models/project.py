from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from database import Base
from models.associations import project_technologies


class Project(Base):
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, index=True)

    slug = Column(String(180), unique=True, nullable=False)
    image_url = Column(String(500), nullable=True)
    image_filename = Column(String(255), nullable=True)
    image_width = Column(Integer, nullable=True)
    image_height = Column(Integer, nullable=True)
    image_size = Column(Integer, nullable=True)
    github_url = Column(String(500), nullable=True)
    demo_url = Column(String(500), nullable=True)

    # Polski
    title_pl = Column(String(150), nullable=False)
    description_pl = Column(Text, nullable=False)

    # Angielski
    title_en = Column(String(150), nullable=True)
    description_en = Column(Text, nullable=True)

    is_published = Column(Boolean,default=False, server_default="false", nullable=False)

    sort_order = Column(Integer,default=0, server_default="0", nullable=False)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

    skills = relationship("Skill", secondary=project_technologies, back_populates="projects")
    @property
    def technologies(self) -> list[str]:
            return [skill.name for skill in self.skills]