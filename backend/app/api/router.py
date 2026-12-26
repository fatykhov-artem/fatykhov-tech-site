from fastapi import APIRouter, HTTPException, status
from sqlalchemy.exc import SQLAlchemyError

from app.api.admin import router as admin_router
from app.api.auth import router as auth_router
from app.api.home import router as home_router
from app.api.media import router as media_router
from app.api.publications import router as publications_router
from app.core.config import settings
from app.core.database import check_database_connection

router = APIRouter()
router.include_router(home_router)
router.include_router(publications_router)
router.include_router(media_router)
router.include_router(auth_router)
router.include_router(admin_router)


@router.get("/", tags=["service"], summary="API root")
async def root() -> dict[str, str]:
    return {"name": settings.app_name, "status": "ok"}


@router.get("/health", tags=["health"], summary="Health check")
def health() -> dict[str, str]:
    try:
        check_database_connection()
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database unavailable",
        ) from exc
    return {"status": "ok", "database": "ok"}
