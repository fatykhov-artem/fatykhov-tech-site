import re

from pydantic import Field, field_validator

from app.schemas.base import ApiModel

_URL_RE = re.compile(r"^https?://", re.IGNORECASE)


class PublicationRead(ApiModel):
    id: int
    image_url: str
    preheader_text: str | None
    type_id: int
    type: str
    type_color: str
    platform: str
    title: str
    link_text: str
    url: str


class PublicationWrite(ApiModel):
    image_url: str = Field(default="", max_length=2048)
    preheader_text: str | None = Field(default=None, max_length=255)
    type_id: int = Field(gt=0)
    platform: str = Field(min_length=1, max_length=100)
    title: str = Field(min_length=1, max_length=500)
    link_text: str = Field(min_length=1, max_length=255)
    url: str = Field(min_length=1, max_length=2048)

    @field_validator("platform", "title", "link_text", "url")
    @classmethod
    def strip_required(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Поле не может быть пустым")
        return cleaned

    @field_validator("image_url")
    @classmethod
    def validate_image_url(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            return ""
        if not (cleaned.startswith("/") or _URL_RE.match(cleaned)):
            raise ValueError("Ссылка на изображение должна начинаться с / или http(s)://")
        return cleaned

    @field_validator("preheader_text")
    @classmethod
    def normalize_preheader_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None

    @field_validator("url")
    @classmethod
    def validate_url(cls, value: str) -> str:
        if not _URL_RE.match(value):
            raise ValueError("URL должен начинаться с http:// или https://")
        return value
