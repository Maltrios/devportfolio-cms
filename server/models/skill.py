from sqlalchemy import Column, Integer, String
from sqlalchemy.orm import relationship
from database import Base
from models.associations import project_technologies

class Skill(Base):
    __tablename__ = "skills"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False)
    category = Column(String(100), nullable=True)
    icon = Column(String(100), nullable=True)
    sort_order = Column(Integer, default=0, server_default="0", nullable=False)

    projects = relationship(
        "Project",
        secondary=project_technologies,
        back_populates="skills"
    )
