from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.models.publication_type import PublicationType


class Publication(Base):
    __tablename__ = "publications"

    id: Mapped[int] = mapped_column(primary_key=True)
    image_url: Mapped[str] = mapped_column(String(2048), nullable=False)
    preheader_text: Mapped[str | None] = mapped_column(String(255), nullable=True)
    type_id: Mapped[int] = mapped_column(
        ForeignKey("publication_types.id"),
        nullable=False,
        index=True,
    )
    platform: Mapped[str] = mapped_column(String(100), nullable=False)
    title: Mapped[str] = mapped_column(Text, nullable=False)
    link_text: Mapped[str] = mapped_column(String(255), nullable=False)
    url: Mapped[str] = mapped_column(String(2048), nullable=False)

    publication_type: Mapped[PublicationType] = relationship(
        back_populates="publications",
        lazy="joined",
    )

    @property
    def type(self) -> str:
        return self.publication_type.name

    @property
    def type_color(self) -> str:
        return self.publication_type.color
