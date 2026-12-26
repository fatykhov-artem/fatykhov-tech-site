import re

from pydantic import Field, field_validator

from app.schemas.base import ApiModel

_COLOR_RE = re.compile(r"^(#[0-9a-fA-F]{3}|#[0-9a-fA-F]{6}|var\(--ftui-[a-z-]+\))$")


class PublicationTypeRead(ApiModel):
    id: int
    name: str
    color: str


class PublicationTypeWrite(ApiModel):
    name: str = Field(min_length=1, max_length=100)
    color: str = Field(min_length=1, max_length=64)

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Введите название типа")
        return cleaned

    @field_validator("color")
    @classmethod
    def validate_color(cls, value: str) -> str:
        cleaned = value.strip()
        if not _COLOR_RE.match(cleaned):
            raise ValueError("Цвет должен быть в формате #RRGGBB или var(--ftui-...)")
        return cleaned
