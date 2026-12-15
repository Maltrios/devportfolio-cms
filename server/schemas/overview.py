from datetime import datetime
from typing import Optional
from pydantic import BaseModel

class ProjectsOverview(BaseModel):
    total: int
    published: int
    draft: int

class CertificatesOverview(BaseModel):
    total: int

class ExperienceOverview(BaseModel):
    total: int
    current: int

class RecentChange(BaseModel):
    id: int
    entity_type: str
    entity_id: Optional[int] = None
    entity_title: str
    action: str
    description: Optional[str] = None
    created_at: datetime

    can_edit: bool

class OverviewResponse(BaseModel):
    projects: ProjectsOverview
    certificates: CertificatesOverview
    experience: ExperienceOverview
    recent_changes: list[RecentChange]
    last_change_at: Optional[datetime] = None