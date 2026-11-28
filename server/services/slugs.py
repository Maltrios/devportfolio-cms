import re
import unicodedata
from typing import Optional

from sqlalchemy.orm import Session

from models.project import Project
_POLISH_MAP = str.maketrans({"ł": "l", "Ł": "L"})


def slugify(text: str) -> str:
    text = text.translate(_POLISH_MAP)
    text = unicodedata.normalize("NFKD", text)
    text = text.encode("ascii", "ignore").decode("ascii")
    text = re.sub(r"[^a-zA-Z0-9]+", "-", text).strip("-").lower()
    return text[:150] or "projekt"


def unique_project_slug(
    db: Session,
    title: str,
    exclude_id: Optional[int] = None
) -> str:
    base = slugify(title)
    slug = base
    counter = 2

    while True:
        query = db.query(Project.id).filter(Project.slug == slug)
        if exclude_id is not None:
            query = query.filter(Project.id != exclude_id)

        if query.first() is None:
            return slug

        slug = f"{base}-{counter}"
        counter += 1