from typing import TYPE_CHECKING

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.publication import Publication


class PublicationType(Base):
    __tablename__ = "publication_types"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    color: Mapped[str] = mapped_column(String(64), nullable=False)

    publications: Mapped[list["Publication"]] = relationship(back_populates="publication_type")
