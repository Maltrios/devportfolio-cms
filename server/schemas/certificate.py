import re
from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

HTTPS_PATTERN = re.compile(r"^https://\S+$", re.IGNORECASE)


class _CertificateValidators(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    @field_validator("credential_url", check_fields=False)
    @classmethod
    def validate_https_url(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return value
        if not HTTPS_PATTERN.match(value):
            raise ValueError(
                "Podaj pełny adres zaczynający się od https:// "
                "(bez spacji)."
            )
        return value

    @field_validator("credential_id", check_fields=False)
    @classmethod
    def blank_to_none(cls, value: Optional[str]) -> Optional[str]:
        return value or None

    @field_validator("obtained_at", check_fields=False)
    @classmethod
    def not_in_future(cls, value: Optional[date]) -> Optional[date]:
        if value is not None and value > date.today():
            raise ValueError("Data uzyskania nie może być z przyszłości.")
        return value


class CertificateCreate(_CertificateValidators):
    name: str = Field(min_length=1, max_length=200)
    issuer: str = Field(min_length=1, max_length=150)
    obtained_at: date
    credential_url: str = Field(min_length=1, max_length=500)
    credential_id: Optional[str] = Field(default=None, max_length=100)


class CertificateUpdate(_CertificateValidators):
    name: Optional[str] = Field(default=None, min_length=1, max_length=200)
    issuer: Optional[str] = Field(default=None, min_length=1, max_length=150)
    obtained_at: Optional[date] = None
    credential_url: Optional[str] = Field(default=None, max_length=500)
    credential_id: Optional[str] = Field(default=None, max_length=100)


class CertificateResponse(BaseModel):
    id: int
    name: str
    issuer: str
    obtained_at: date
    credential_url: str
    credential_id: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


class IssuerCount(BaseModel):
    issuer: str
    count: int


class CertificateListResponse(BaseModel):
    items: list[CertificateResponse]
    total: int
    page: int
    page_size: int
    all_count: int
    issuers: list[IssuerCount]