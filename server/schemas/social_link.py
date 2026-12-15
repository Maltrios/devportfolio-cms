import re
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

URL_PATTERN = re.compile(r"^https?://\S+$", re.IGNORECASE)


class _SocialLinkValidators(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    @field_validator("url", check_fields=False)
    @classmethod
    def validate_url(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return value
        if not URL_PATTERN.match(value):
            raise ValueError(
                "Adres musi zaczynać się od http:// lub https:// "
                "i nie może zawierać spacji."
            )
        return value


class SocialLinkCreate(_SocialLinkValidators):
    platform: str = Field(min_length=1, max_length=50)
    url: str = Field(min_length=1, max_length=500)
    is_visible: bool = True
    # Brak wartości = link ląduje na końcu listy
    sort_order: Optional[int] = Field(default=None, ge=0)


class SocialLinkUpdate(_SocialLinkValidators):
    platform: Optional[str] = Field(default=None, min_length=1, max_length=50)
    url: Optional[str] = Field(default=None, max_length=500)
    is_visible: Optional[bool] = None
    sort_order: Optional[int] = Field(default=None, ge=0)


class SocialLinkResponse(BaseModel):
    id: int
    platform: str
    url: str
    is_visible: bool
    sort_order: int

    model_config = ConfigDict(from_attributes=True)