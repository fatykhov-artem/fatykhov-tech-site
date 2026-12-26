import base64
import re
from pathlib import Path

import pytest
from helpers import login

from app.core.config import get_settings
from app.main import app
from app.services.media_storage import (
    ImageTooLargeError,
    MediaStorage,
    UnsupportedImageTypeError,
    detect_image_extension,
)

PNG_BYTES = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAusB9Y9Z0ZkAAAAASUVORK5CYII="
)


def upload_file(client, content: bytes, filename: str = "cover.png", content_type: str = "image/png", csrf: str | None = None):
    headers = {"X-CSRF-Token": csrf} if csrf else None
    return client.post(
        "/api/admin/uploads/images",
        files={"file": (filename, content, content_type)},
        headers=headers,
    )


def test_detect_image_extensions():
    assert detect_image_extension(PNG_BYTES) == ".png"
    assert detect_image_extension(b"\xff\xd8\xff\xe0" + b"0" * 20) == ".jpg"
    assert detect_image_extension(b"GIF89a" + b"0" * 20) == ".gif"
    assert detect_image_extension(b"RIFF1234WEBP" + b"0" * 20) == ".webp"
    assert detect_image_extension(b"<html>not an image</html>") is None


def test_media_storage_security_helpers(tmp_path):
    storage = MediaStorage(tmp_path / "media", "http://testserver", 128)

    stored = storage.save_image(PNG_BYTES)
    assert re.match(r"^[a-f0-9]{32}\.png$", stored.filename)
    assert stored.url == f"http://testserver/media/{stored.filename}"
    assert storage.resolve_public_file(stored.filename) is not None
    assert storage.resolve_public_file("../secret.png") is None
    assert storage.resolve_public_file("..\\secret.png") is None
    assert storage.resolve_public_file("not-a-valid-name.png") is None

    second = storage.save_image(PNG_BYTES)
    assert second.filename != stored.filename

    with pytest.raises(UnsupportedImageTypeError):
        storage.save_image(b"<script>alert(1)</script>")

    with pytest.raises(ImageTooLargeError):
        storage.save_image(PNG_BYTES + b"0" * 200)


def test_upload_requires_admin_and_csrf(env, monkeypatch):
    unauthorized = upload_file(env.client, PNG_BYTES)
    assert unauthorized.status_code == 401

    login_response, _ = login(env, monkeypatch)
    csrf = login_response.json()["csrfToken"]

    missing_csrf = upload_file(env.client, PNG_BYTES)
    assert missing_csrf.status_code == 403
    assert missing_csrf.json()["detail"]["code"] == "csrf_failed"

    media_dir = Path(env.settings.media_root)
    assert not media_dir.exists() or not any(media_dir.iterdir())


def test_upload_image_and_public_access(env, monkeypatch):
    login_response, _ = login(env, monkeypatch)
    csrf = login_response.json()["csrfToken"]

    uploaded = upload_file(env.client, PNG_BYTES, "My Photo.PNG", "image/png", csrf)
    assert uploaded.status_code == 201
    body = uploaded.json()
    assert re.match(r"^[a-f0-9]{32}\.png$", body["filename"])
    assert body["url"] == f"http://testserver/media/{body['filename']}"
    assert "PNG" not in uploaded.text or body["filename"] in uploaded.text
    assert env.settings.telegram_bot_token not in uploaded.text

    stored_path = Path(env.settings.media_root) / body["filename"]
    assert stored_path.is_file()
    assert stored_path.read_bytes() == PNG_BYTES

    public = env.second_client.get(f"/media/{body['filename']}")
    assert public.status_code == 200
    assert public.headers["content-type"] == "image/png"
    assert public.headers["x-content-type-options"] == "nosniff"
    assert public.content == PNG_BYTES

    missing = env.second_client.get("/media/0123456789abcdef0123456789abcdef.png")
    assert missing.status_code == 404

    for traversal_path in (
        "/media/..%2Fsecret.png",
        "/media/%2e%2e%2fsecret.png",
        "/media/../secret.png",
        "/media/abc.png",
    ):
        assert env.second_client.get(traversal_path).status_code == 404


def test_upload_rejects_fake_image_and_oversized_file(env, monkeypatch):
    login_response, _ = login(env, monkeypatch)
    csrf = login_response.json()["csrfToken"]

    fake = upload_file(
        env.client,
        b"<html><script>alert(1)</script></html>",
        "cover.png",
        "image/png",
        csrf,
    )
    assert fake.status_code == 415
    assert fake.json()["detail"]["code"] == "unsupported_image_type"

    small_settings = env.settings.model_copy(update={"media_max_upload_bytes": 16})
    app.dependency_overrides[get_settings] = lambda: small_settings

    oversized = upload_file(env.client, PNG_BYTES, "big.png", "image/png", csrf)
    assert oversized.status_code == 413
    assert oversized.json()["detail"]["code"] == "file_too_large"

    media_dir = Path(env.settings.media_root)
    assert not media_dir.exists() or not any(media_dir.iterdir())


def test_uploaded_image_is_reused_by_publication(env, monkeypatch):
    login_response, _ = login(env, monkeypatch)
    csrf = login_response.json()["csrfToken"]
    headers = {"X-CSRF-Token": csrf}

    uploaded = upload_file(env.client, PNG_BYTES, "cover.png", "image/png", csrf)
    assert uploaded.status_code == 201
    image_url = uploaded.json()["url"]

    type_response = env.client.post(
        "/api/admin/publication-types",
        json={"name": "Фото", "color": "#6aabff"},
        headers=headers,
    )
    assert type_response.status_code == 201
    type_id = type_response.json()["id"]

    created = env.client.post(
        "/api/admin/publications",
        json={
            "imageUrl": image_url,
            "preheaderText": "example.com",
            "typeId": type_id,
            "platform": "Blog",
            "title": "Публикация с загруженной обложкой",
            "linkText": "Читать",
            "url": "https://example.com/post",
        },
        headers=headers,
    )
    assert created.status_code == 201
    assert created.json()["imageUrl"] == image_url

    # A new storage instance (as after a backend restart) still resolves the file.
    restarted_storage = MediaStorage(
        env.settings.media_root,
        env.settings.media_public_base_url,
        env.settings.media_max_upload_bytes,
    )
    assert restarted_storage.resolve_public_file(uploaded.json()["filename"]) is not None
