from app.schemas.base import ApiModel


class UploadedImageRead(ApiModel):
    url: str
    filename: str
