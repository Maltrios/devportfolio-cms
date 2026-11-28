from datetime import date, datetime
from typing import Literal, Optional

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)

WorkMode = Literal["zdalnie", "hybrydowo", "stacjonarnie"]


def check_experience_dates(
    start_date: date,
    end_date: Optional[date],
    is_current: bool
) -> None:
    if is_current and end_date is not None:
        raise ValueError(
            "Aktualne stanowisko nie może mieć daty zakończenia."
        )
    if not is_current and end_date is None:
        raise ValueError(
            "Podaj datę zakończenia albo zaznacz, że nadal pracujesz "
            "na tym stanowisku."
        )
    if end_date is not None and end_date < start_date:
        raise ValueError(
            "Data zakończenia nie może być wcześniejsza niż data rozpoczęcia."
        )


class _ExperienceValidators(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    @field_validator(
        "employment_type", "work_mode", "description_en",
        mode="before", check_fields=False
    )
    @classmethod
    def blank_to_none(cls, value):
        # mode="before": musi zadziałać PRZED sprawdzeniem typu Literal,
        # inaczej pusty string z selecta dałby błąd 422
        if isinstance(value, str) and not value.strip():
            return None
        return value


class ExperienceCreate(_ExperienceValidators):
    position: str = Field(min_length=1, max_length=150)
    company: str = Field(min_length=1, max_length=150)

    start_date: date
    end_date: Optional[date] = None
    is_current: bool = False

    employment_type: Optional[str] = Field(default=None, max_length=50)
    work_mode: Optional[WorkMode] = None

    description_pl: str = Field(min_length=1)
    description_en: Optional[str] = None

    @model_validator(mode="after")
    def validate_dates(self):
        check_experience_dates(
            self.start_date, self.end_date, self.is_current
        )
        return self


class ExperienceUpdate(_ExperienceValidators):
    position: Optional[str] = Field(default=None, min_length=1, max_length=150)
    company: Optional[str] = Field(default=None, min_length=1, max_length=150)

    start_date: Optional[date] = None
    end_date: Optional[date] = None
    is_current: Optional[bool] = None

    employment_type: Optional[str] = Field(default=None, max_length=50)
    work_mode: Optional[WorkMode] = None

    description_pl: Optional[str] = Field(default=None, min_length=1)
    description_en: Optional[str] = None


class ExperienceResponse(BaseModel):
    id: int
    position: str
    company: str

    start_date: date
    end_date: Optional[date] = None
    is_current: bool

    employment_type: Optional[str] = None
    work_mode: Optional[str] = None

    description_pl: str
    description_en: Optional[str] = None

    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class ExperienceCounts(BaseModel):
    all: int
    current: int
    finished: int


class ExperienceListResponse(BaseModel):
    items: list[ExperienceResponse]
    total: int
    page: int
    page_size: int
    counts: ExperienceCounts