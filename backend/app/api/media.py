from typing import Annotated

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.responses import FileResponse

from app.api.auth_dependencies import require_admin_write
from app.core.config import Settings, get_settings
from app.schemas.media import UploadedImageRead
from app.services.media_storage import (
    ImageTooLargeError,
    MediaStorage,
    UnsupportedImageTypeError,
    media_type_for_filename,
)

router = APIRouter(tags=["media"])


def get_media_storage(settings: Settings = Depends(get_settings)) -> MediaStorage:
    return MediaStorage(
        root=settings.media_root,
        public_base_url=settings.media_public_base_url,
        max_upload_bytes=settings.media_max_upload_bytes,
    )


MediaStorageDep = Annotated[MediaStorage, Depends(get_media_storage)]


@router.post(
    "/api/admin/uploads/images",
    response_model=UploadedImageRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_admin_write)],
    summary="Upload a publication cover image",
)
async def upload_image(
    file: Annotated[UploadFile, File(...)],
    storage: MediaStorageDep,
    settings: Settings = Depends(get_settings),
) -> UploadedImageRead:
    data = bytearray()
    while True:
        chunk = await file.read(1024 * 1024)
        if not chunk:
            break
        data.extend(chunk)
        if len(data) > settings.media_max_upload_bytes:
            await file.close()
            raise HTTPException(
                status_code=status.HTTP_413_CONTENT_TOO_LARGE,
                detail={"code": "file_too_large", "message": "Файл слишком большой"},
            )
    await file.close()

    try:
        stored = storage.save_image(bytes(data))
    except ImageTooLargeError as exc:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail={"code": "file_too_large", "message": "Файл слишком большой"},
        ) from exc
    except UnsupportedImageTypeError as exc:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail={
                "code": "unsupported_image_type",
                "message": "Поддерживаются только JPEG, PNG, WebP и GIF",
            },
        ) from exc

    return UploadedImageRead(url=stored.url, filename=stored.filename)


@router.get(
    "/media/{filename}",
    summary="Get an uploaded image",
    response_class=FileResponse,
)
def get_uploaded_image(
    filename: str,
    storage: MediaStorageDep,
) -> FileResponse:
    path = storage.resolve_public_file(filename)
    media_type = media_type_for_filename(filename)
    if path is None or media_type is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Файл не найден",
        )
    return FileResponse(
        path,
        media_type=media_type,
        headers={
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "public, max-age=31536000, immutable",
        },
    )
