from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload

from app.api.auth_dependencies import require_admin_session, require_admin_write
from app.core.database import get_db
from app.models.publication import Publication
from app.models.publication_type import PublicationType
from app.schemas.publication import PublicationRead, PublicationWrite
from app.schemas.publication_type import PublicationTypeRead, PublicationTypeWrite

router = APIRouter(prefix="/api/admin", tags=["admin"])

DbSession = Annotated[Session, Depends(get_db)]


def _get_publication(session: Session, publication_id: int) -> Publication:
    publication = session.get(Publication, publication_id)
    if publication is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "publication_not_found", "message": "Публикация не найдена"},
        )
    return publication


def _get_type(session: Session, type_id: int) -> PublicationType:
    publication_type = session.get(PublicationType, type_id)
    if publication_type is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "type_not_found", "message": "Тип публикации не найден"},
        )
    return publication_type


def _ensure_type_name_available(
    session: Session,
    name: str,
    exclude_id: int | None = None,
) -> None:
    normalized = name.strip().casefold()
    existing_types = session.scalars(select(PublicationType)).all()
    for existing in existing_types:
        if existing.id != exclude_id and existing.name.strip().casefold() == normalized:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"code": "type_exists", "message": "Тип с таким названием уже существует"},
            )


@router.get(
    "/publications",
    response_model=list[PublicationRead],
    dependencies=[Depends(require_admin_session)],
    summary="List publications for the administrator",
)
def list_admin_publications(session: DbSession) -> list[Publication]:
    statement = (
        select(Publication)
        .options(joinedload(Publication.publication_type))
        .order_by(Publication.id)
    )
    return list(session.scalars(statement).unique().all())


@router.post(
    "/publications",
    response_model=PublicationRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_admin_write)],
    summary="Create a publication",
)
def create_publication(payload: PublicationWrite, session: DbSession) -> Publication:
    publication_type = _get_type(session, payload.type_id)
    values = payload.model_dump(exclude={"type_id"})
    publication = Publication(**values, publication_type=publication_type)
    session.add(publication)
    session.commit()
    session.refresh(publication)
    return publication


@router.put(
    "/publications/{publication_id}",
    response_model=PublicationRead,
    dependencies=[Depends(require_admin_write)],
    summary="Update a publication",
)
def update_publication(
    publication_id: int,
    payload: PublicationWrite,
    session: DbSession,
) -> Publication:
    publication = _get_publication(session, publication_id)
    publication_type = _get_type(session, payload.type_id)
    for field, value in payload.model_dump(exclude={"type_id"}).items():
        setattr(publication, field, value)
    publication.publication_type = publication_type
    session.commit()
    session.refresh(publication)
    return publication


@router.delete(
    "/publications/{publication_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_admin_write)],
    summary="Delete a publication",
)
def delete_publication(publication_id: int, session: DbSession) -> None:
    publication = _get_publication(session, publication_id)
    session.delete(publication)
    session.commit()


@router.get(
    "/publication-types",
    response_model=list[PublicationTypeRead],
    dependencies=[Depends(require_admin_session)],
    summary="List publication types",
)
def list_publication_types(session: DbSession) -> list[PublicationType]:
    statement = select(PublicationType).order_by(PublicationType.id)
    return list(session.scalars(statement).all())


@router.post(
    "/publication-types",
    response_model=PublicationTypeRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_admin_write)],
    summary="Create a publication type",
)
def create_publication_type(
    payload: PublicationTypeWrite,
    session: DbSession,
) -> PublicationType:
    _ensure_type_name_available(session, payload.name)
    publication_type = PublicationType(name=payload.name, color=payload.color)
    session.add(publication_type)
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "type_exists", "message": "Тип с таким названием уже существует"},
        ) from None
    session.refresh(publication_type)
    return publication_type


@router.put(
    "/publication-types/{type_id}",
    response_model=PublicationTypeRead,
    dependencies=[Depends(require_admin_write)],
    summary="Update a publication type",
)
def update_publication_type(
    type_id: int,
    payload: PublicationTypeWrite,
    session: DbSession,
) -> PublicationType:
    publication_type = _get_type(session, type_id)
    name_changed = payload.name.strip() != publication_type.name.strip()
    if name_changed:
        _ensure_type_name_available(session, payload.name, exclude_id=type_id)
    publication_type.name = payload.name
    publication_type.color = payload.color
    try:
        session.commit()
    except IntegrityError:
        session.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "type_exists", "message": "Тип с таким названием уже существует"},
        ) from None
    session.refresh(publication_type)
    return publication_type
