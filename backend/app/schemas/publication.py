from app.schemas.base import ApiModel


class PublicationRead(ApiModel):
    id: int
    image_url: str
    accent_color: str
    preheader_color: str
    preheader_text: str | None
    type: str
    platform: str
    title: str
    link_text: str
    url: str
