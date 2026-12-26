from typing import Literal

from pydantic import Field

from app.schemas.base import ApiModel


class Link(ApiModel):
    label: str
    href: str
    id: str | None = None
    new_tab: bool = False


class SocialLink(Link):
    icon: Literal["habr", "github", "telegram"]
    new_tab: bool = True


class Hero(ApiModel):
    heading: list[str] = Field(min_length=1)
    subtitle: list[str] = Field(min_length=1)
    handle: Link | None = None
    socials: list[SocialLink] = Field(default_factory=list)
    action: Link | None = None
    id: str
    canvas_id: str | None = None
    node: str | None = None
    content_node: str | None = None
    animated: bool = True


class Footer(ApiModel):
    label: str
    links: list[Link] = Field(default_factory=list)
    node: str | None = None


class HomeContent(ApiModel):
    hero: Hero
    footer: Footer
