import os
import re
import secrets
from dataclasses import dataclass
from pathlib import Path

_FILENAME_RE = re.compile(r"^[a-f0-9]{32}\.(jpg|png|gif|webp)$")
_MEDIA_TYPES = {
    ".jpg": "image/jpeg",
    ".png": "image/png",
    ".gif": "image/gif",
    ".webp": "image/webp",
}


class UnsupportedImageTypeError(Exception):
    pass


class ImageTooLargeError(Exception):
    pass


@dataclass(frozen=True)
class StoredImage:
    filename: str
    url: str
    media_type: str


def detect_image_extension(data: bytes) -> str | None:
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if data.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if data[:6] in {b"GIF87a", b"GIF89a"}:
        return ".gif"
    if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ".webp"
    return None


def media_type_for_filename(filename: str) -> str | None:
    if not _FILENAME_RE.match(filename):
        return None
    return _MEDIA_TYPES.get(Path(filename).suffix)


class MediaStorage:
    def __init__(self, root: str | Path, public_base_url: str, max_upload_bytes: int) -> None:
        self._root = Path(root)
        self._public_base_url = public_base_url.rstrip("/")
        self._max_upload_bytes = max_upload_bytes

    @property
    def root(self) -> Path:
        return self._root.resolve()

    def save_image(self, data: bytes) -> StoredImage:
        if not data:
            raise UnsupportedImageTypeError()
        if len(data) > self._max_upload_bytes:
            raise ImageTooLargeError()
        extension = detect_image_extension(data)
        if extension is None:
            raise UnsupportedImageTypeError()

        root = self.root
        root.mkdir(parents=True, exist_ok=True)
        target = self._allocate_target(root, extension)
        temp_path = root / f".upload-{secrets.token_hex(8)}.tmp"
        try:
            temp_path.write_bytes(data)
            try:
                temp_path.chmod(0o644)
            except OSError:
                pass
            os.replace(temp_path, target)
        finally:
            if temp_path.exists():
                temp_path.unlink(missing_ok=True)

        url = f"{self._public_base_url}/media/{target.name}" if self._public_base_url else f"/media/{target.name}"
        return StoredImage(
            filename=target.name,
            url=url,
            media_type=_MEDIA_TYPES[extension],
        )

    def resolve_public_file(self, filename: str) -> Path | None:
        if not _FILENAME_RE.match(filename):
            return None
        root = self.root
        candidate = (root / filename).resolve()
        if candidate.parent != root or not candidate.is_file():
            return None
        return candidate

    def _allocate_target(self, root: Path, extension: str) -> Path:
        for _ in range(5):
            filename = f"{secrets.token_hex(16)}{extension}"
            target = (root / filename).resolve()
            if target.parent != root:
                raise ValueError("Invalid storage path")
            if not target.exists():
                return target
        raise RuntimeError("Unable to allocate a unique media filename")
