from sqlalchemy import Table, Column, Integer, ForeignKey
from database import Base

project_technologies = Table(
    "project_technologies",
    Base.metadata,
    Column(
        "project_id",
        Integer,
        ForeignKey("projects.id", ondelete="CASCADE"),
        primary_key=True
    ),
    Column(
        "skill_id",
        Integer,
        ForeignKey("skills.id", ondelete="CASCADE"),
        primary_key=True
    )
)
