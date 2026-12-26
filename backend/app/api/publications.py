from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.database import get_db
from app.models.publication import Publication
from app.schemas.publication import PublicationRead

router = APIRouter(prefix="/api", tags=["publications"])

DbSession = Annotated[Session, Depends(get_db)]


@router.get(
    "/publications",
    response_model=list[PublicationRead],
    summary="List publications",
)
def list_publications(session: DbSession) -> list[Publication]:
    statement = (
        select(Publication)
        .options(joinedload(Publication.publication_type))
        .order_by(Publication.id)
    )
    return list(session.scalars(statement).unique().all())
