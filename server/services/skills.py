from sqlalchemy import func
from sqlalchemy.orm import Session

from models.skill import Skill


def get_or_create_skills(db: Session, names: list[str]) -> list[Skill]:
    skills: list[Skill] = []

    for name in names:
        skill = db.query(Skill).filter(
            func.lower(Skill.name) == name.lower()
        ).first()

        if skill is None:
            skill = Skill(name=name)
            db.add(skill)
            db.flush()

        skills.append(skill)

    return skills