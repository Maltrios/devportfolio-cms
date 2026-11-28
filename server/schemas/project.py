import re
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

URL_PATTERN = re.compile(r"^https?://\S+$", re.IGNORECASE)


class _ProjectValidators(BaseModel):

    model_config = ConfigDict(str_strip_whitespace=True)

    @field_validator("github_url", "demo_url", check_fields=False)
    @classmethod
    def validate_url(cls, value: Optional[str]) -> Optional[str]:
        if value is None or value == "":
            return None
        if not URL_PATTERN.match(value):
            raise ValueError(
                "Adres musi zaczynać się od http:// lub https:// "
                "i nie może zawierać spacji."
            )
        return value

    @field_validator("title_en", "description_en", check_fields=False)
    @classmethod
    def blank_to_none(cls, value: Optional[str]) -> Optional[str]:
        return value or None

    @field_validator("technologies", check_fields=False)
    @classmethod
    def clean_technologies(
        cls, value: Optional[list[str]]
    ) -> Optional[list[str]]:
        if value is None:
            return value

        seen: set[str] = set()
        result: list[str] = []

        for item in value:
            name = item.strip()
            if not name:
                continue
            if len(name) > 100:
                raise ValueError(
                    "Nazwa technologii może mieć maksymalnie 100 znaków."
                )
            key = name.lower()
            if key in seen:
                continue
            seen.add(key)
            result.append(name)

        if not result:
            raise ValueError("Podaj co najmniej jedną technologię.")

        return result


class ProjectCreate(_ProjectValidators):
    title_pl: str = Field(min_length=1, max_length=150)
    description_pl: str = Field(min_length=1)
    title_en: Optional[str] = Field(default=None, max_length=150)
    description_en: Optional[str] = None


    github_url: Optional[str] = Field(default=None, max_length=500)
    demo_url: Optional[str] = Field(default=None, max_length=500)

    technologies: list[str] = Field(min_length=1, max_length=20)
    is_published: bool = False


class ProjectUpdate(_ProjectValidators):
    title_pl: Optional[str] = Field(default=None, min_length=1, max_length=150)
    description_pl: Optional[str] = Field(default=None, min_length=1)
    title_en: Optional[str] = Field(default=None, max_length=150)
    description_en: Optional[str] = None


    github_url: Optional[str] = Field(default=None, max_length=500)
    demo_url: Optional[str] = Field(default=None, max_length=500)

    technologies: Optional[list[str]] = Field(default=None, max_length=20)
    is_published: Optional[bool] = None


class ProjectResponse(BaseModel):
    id: int
    slug: str

    title_pl: str
    description_pl: str
    title_en: Optional[str] = None
    description_en: Optional[str] = None

    image_url: Optional[str] = None
    image_filename: Optional[str] = None
    image_width: Optional[int] = None
    image_height: Optional[int] = None
    image_size: Optional[int] = None
    
    github_url: Optional[str] = None
    demo_url: Optional[str] = None

    technologies: list[str]
    is_published: bool
    sort_order: int

    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class ProjectCounts(BaseModel):
    all: int
    published: int
    draft: int


class ProjectListResponse(BaseModel):
    items: list[ProjectResponse]
    total: int
    page: int
    page_size: int
    counts: ProjectCounts