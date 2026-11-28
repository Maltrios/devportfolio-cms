from typing import Optional

from sqlalchemy.orm import Session

from models.activity_log import ActivityLog


def log_activity(
    db: Session,
    *,
    entity_type: str,
    entity_id: Optional[int],
    entity_title: str,
    action: str,
    description: Optional[str] = None
) -> None:
    db.add(
        ActivityLog(
            entity_type=entity_type,
            entity_id=entity_id,
            entity_title=entity_title[:200],
            action=action,
            description=description
        )
    )