from helpers import login

from app.models.publication_type import PublicationType


def publication_payload(type_id: int, **overrides):
    payload = {
        "imageUrl": "https://cdn.example.com/cover.jpg",
        "preheaderText": "example.com",
        "typeId": type_id,
        "platform": "Blog",
        "title": "Публикация с внешней обложкой",
        "linkText": "Читать статью",
        "url": "https://example.com/post",
    }
    payload.update(overrides)
    return payload


def test_publication_types_unauthorized(env):
    assert env.client.get("/api/admin/publication-types").status_code == 401
    assert env.client.post(
        "/api/admin/publication-types",
        json={"name": "Новый", "color": "#ffd66a"},
    ).status_code == 401
    assert env.client.put(
        "/api/admin/publication-types/1",
        json={"name": "Новый", "color": "#ffd66a"},
    ).status_code == 401


def test_publication_type_crud_and_recolor_updates_publications(env, monkeypatch):
    login_response, _ = login(env, monkeypatch)
    headers = {"X-CSRF-Token": login_response.json()["csrfToken"]}

    created_type = env.client.post(
        "/api/admin/publication-types",
        json={"name": "Заметка", "color": "#ffd66a"},
        headers=headers,
    )
    assert created_type.status_code == 201
    type_data = created_type.json()
    type_id = type_data["id"]
    assert type_data == {"id": type_id, "name": "Заметка", "color": "#ffd66a"}

    duplicate = env.client.post(
        "/api/admin/publication-types",
        json={"name": "  заметка ", "color": "#6aabff"},
        headers=headers,
    )
    assert duplicate.status_code == 409
    assert duplicate.json()["detail"]["code"] == "type_exists"

    missing_csrf = env.client.post(
        "/api/admin/publication-types",
        json={"name": "Без CSRF", "color": "#6aabff"},
    )
    assert missing_csrf.status_code == 403

    created_publication = env.client.post(
        "/api/admin/publications",
        json=publication_payload(type_id),
        headers=headers,
    )
    assert created_publication.status_code == 201
    publication = created_publication.json()
    assert publication["typeId"] == type_id
    assert publication["type"] == "Заметка"
    assert publication["typeColor"] == "#ffd66a"
    assert publication["imageUrl"] == "https://cdn.example.com/cover.jpg"

    updated_type = env.client.put(
        f"/api/admin/publication-types/{type_id}",
        json={"name": "Заметка", "color": "#ff5a5a"},
        headers=headers,
    )
    assert updated_type.status_code == 200
    assert updated_type.json()["color"] == "#ff5a5a"

    public_list = env.client.get("/api/publications")
    assert public_list.status_code == 200
    public_item = next(item for item in public_list.json() if item["id"] == publication["id"])
    assert public_item["typeColor"] == "#ff5a5a"

    types = env.client.get("/api/admin/publication-types")
    assert types.status_code == 200
    assert any(item["id"] == type_id and item["color"] == "#ff5a5a" for item in types.json())


def test_publication_type_update_requires_csrf_and_handles_legacy_case_variants(env, monkeypatch):
    login_response, _ = login(env, monkeypatch)
    headers = {"X-CSRF-Token": login_response.json()["csrfToken"]}

    created = env.client.post(
        "/api/admin/publication-types",
        json={"name": "Legacy Note", "color": "#ffd66a"},
        headers=headers,
    )
    assert created.status_code == 201
    type_id = created.json()["id"]

    missing_csrf = env.client.put(
        f"/api/admin/publication-types/{type_id}",
        json={"name": "Legacy Note", "color": "#6aabff"},
    )
    assert missing_csrf.status_code == 403
    assert missing_csrf.json()["detail"]["code"] == "csrf_failed"

    # Legacy data may contain case-variant duplicates; a color-only edit must still work.
    with env.session_factory() as session:
        session.add(PublicationType(name="legacy note", color="#111111"))
        session.commit()

    recolor = env.client.put(
        f"/api/admin/publication-types/{type_id}",
        json={"name": "Legacy Note", "color": "#6aabff"},
        headers=headers,
    )
    assert recolor.status_code == 200
    assert recolor.json()["color"] == "#6aabff"

    rename = env.client.put(
        f"/api/admin/publication-types/{type_id}",
        json={"name": "LEGACY NOTE", "color": "#6aabff"},
        headers=headers,
    )
    assert rename.status_code == 409
    assert rename.json()["detail"]["code"] == "type_exists"


def test_publication_requires_existing_type(env, monkeypatch):
    login_response, _ = login(env, monkeypatch)
    headers = {"X-CSRF-Token": login_response.json()["csrfToken"]}

    response = env.client.post(
        "/api/admin/publications",
        json=publication_payload(999999),
        headers=headers,
    )
    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "type_not_found"
