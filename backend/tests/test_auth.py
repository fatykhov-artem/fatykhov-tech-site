import logging

from fastapi.testclient import TestClient
from helpers import (
    login,
    request_code,
    set_code_sequence,
    verify_code,
)

from app.core.config import get_settings
from app.main import app
from app.models.publication import Publication
from app.models.publication_type import PublicationType
from app.services.admin_auth import AuthService, get_auth_service


def publication_payload(type_id: int = 1, **overrides):
    payload = {
        "imageUrl": "/images/publications/cover-01.svg",
        "preheaderText": "telegram.org",
        "typeId": type_id,
        "platform": "Telegram",
        "title": "Тестовая публикация",
        "linkText": "Читать пост",
        "url": "https://example.com/post",
    }
    payload.update(overrides)
    return payload



def test_session_absent_and_admin_api_unauthorized(env):
    session = env.client.get("/api/auth/session")
    assert session.status_code == 200
    assert session.json() == {"authenticated": False, "csrfToken": None, "expiresIn": None}

    assert env.client.get("/api/admin/publications").status_code == 401
    assert env.client.post("/api/admin/publications", json=publication_payload()).status_code == 401
    assert env.client.put("/api/admin/publications/1", json=publication_payload()).status_code == 401
    assert env.client.delete("/api/admin/publications/1").status_code == 401


def test_request_code_sends_telegram_without_leaking_code(env, monkeypatch):
    set_code_sequence(monkeypatch, env, ["48291"])

    response = request_code(env.client)

    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "sent"
    assert body["expiresIn"] == 30
    assert body["retryAfter"] == 10
    assert "code" not in body
    assert "48291" not in response.text
    assert env.settings.telegram_bot_token not in response.text
    assert env.telegram.codes == ["48291"]

    set_cookie = response.headers.get("set-cookie", "")
    assert "ft_auth_request=" in set_cookie
    assert "HttpOnly" in set_cookie
    assert "SameSite=lax" in set_cookie
    assert "Secure" not in set_cookie


def test_successful_authorization_and_session_persistence(env, monkeypatch):
    response, code = login(env, monkeypatch)

    body = response.json()
    assert body["status"] == "ok"
    assert body["csrfToken"]
    assert code not in response.text
    assert env.settings.telegram_bot_token not in response.text

    session_cookie = response.headers.get("set-cookie", "")
    assert "ft_admin_session=" in session_cookie
    assert "HttpOnly" in session_cookie
    assert "SameSite=lax" in session_cookie

    session = env.client.get("/api/auth/session")
    assert session.status_code == 200
    assert session.json()["authenticated"] is True
    assert session.json()["csrfToken"] == body["csrfToken"]

    # Session survives subsequent requests.
    assert env.client.get("/api/admin/publications").status_code == 200
    assert env.client.get("/api/auth/session").json()["authenticated"] is True


def test_invalid_code_is_rejected_and_retry_is_possible(env, monkeypatch):
    set_code_sequence(monkeypatch, env, ["48291"])
    assert request_code(env.client).status_code == 200

    invalid = verify_code(env.client, "00000")
    assert invalid.status_code == 400
    assert invalid.json()["detail"]["code"] == "invalid_code"
    assert invalid.json()["detail"]["attemptsLeft"] == 4
    assert env.client.get("/api/auth/session").json()["authenticated"] is False

    valid = verify_code(env.client, "48291")
    assert valid.status_code == 200


def test_expired_code_is_rejected(env, monkeypatch):
    set_code_sequence(monkeypatch, env, ["48291"])
    assert request_code(env.client).status_code == 200
    env.clock.advance(env.settings.auth_code_ttl_seconds + 1)

    expired = verify_code(env.client, "48291")
    assert expired.status_code == 400
    assert expired.json()["detail"]["code"] == "code_expired"
    assert env.client.get("/api/auth/session").json()["authenticated"] is False


def test_resend_invalidates_previous_code(env, monkeypatch):
    set_code_sequence(monkeypatch, env, ["48291", "73319"])
    assert request_code(env.client).status_code == 200
    env.clock.advance(env.settings.auth_resend_cooldown_seconds + 1)

    resent = request_code(env.client, resend=True)
    assert resent.status_code == 200
    assert resent.json()["status"] == "sent"
    assert env.telegram.codes == ["48291", "73319"]

    old_code = verify_code(env.client, "48291")
    assert old_code.status_code == 400
    assert old_code.json()["detail"]["code"] == "invalid_code"

    new_code = verify_code(env.client, "73319")
    assert new_code.status_code == 200


def test_reused_code_is_rejected(env, monkeypatch):
    first, code = login(env, monkeypatch)

    second = verify_code(env.client, code)
    assert second.status_code == 400
    assert second.json()["detail"]["code"] in {"invalid_code", "code_expired"}
    assert first.status_code == 200
    assert env.client.get("/api/auth/session").json()["authenticated"] is True


def test_code_from_another_browser_is_rejected(env, monkeypatch):
    set_code_sequence(monkeypatch, env, ["48291"])
    assert request_code(env.client).status_code == 200

    other_browser = verify_code(env.second_client, "48291")
    assert other_browser.status_code == 400
    assert other_browser.json()["detail"]["code"] == "invalid_request"
    assert env.second_client.get("/api/auth/session").json()["authenticated"] is False

    owner = verify_code(env.client, "48291")
    assert owner.status_code == 200


def test_too_many_attempts_invalidates_code(env, monkeypatch):
    set_code_sequence(monkeypatch, env, ["48291"])
    assert request_code(env.client).status_code == 200

    for attempt in range(1, env.settings.auth_max_attempts):
        response = verify_code(env.client, "00000")
        assert response.status_code == 400
        assert response.json()["detail"]["attemptsLeft"] == env.settings.auth_max_attempts - attempt

    blocked = verify_code(env.client, "00000")
    assert blocked.status_code == 429
    assert blocked.json()["detail"]["code"] == "too_many_attempts"

    correct = verify_code(env.client, "48291")
    assert correct.status_code == 400
    assert env.client.get("/api/auth/session").json()["authenticated"] is False


def test_resend_rate_limit_and_refresh_do_not_send_new_code(env, monkeypatch):
    set_code_sequence(monkeypatch, env, ["48291", "73319"])
    assert request_code(env.client).status_code == 200
    assert len(env.telegram.codes) == 1

    limited = request_code(env.client, resend=True)
    assert limited.status_code == 429
    assert limited.json()["detail"]["code"] == "rate_limited"
    assert limited.json()["detail"]["retryAfter"] > 0
    assert len(env.telegram.codes) == 1

    refresh = request_code(env.client)
    assert refresh.status_code == 200
    assert refresh.json()["status"] == "active"
    assert len(env.telegram.codes) == 1

    other_browser = request_code(env.second_client)
    assert other_browser.status_code == 429
    assert len(env.telegram.codes) == 1

    env.clock.advance(env.settings.auth_resend_cooldown_seconds + 1)
    resent = request_code(env.client, resend=True)
    assert resent.status_code == 200
    assert len(env.telegram.codes) == 2


def test_telegram_error_is_safe_and_rate_limited(env, monkeypatch):
    env.telegram.fail = True
    set_code_sequence(monkeypatch, env, ["48291", "73319"])

    failed = request_code(env.client)
    assert failed.status_code == 502
    assert failed.json()["detail"]["code"] == "telegram_error"
    assert env.settings.telegram_bot_token not in failed.text
    assert "48291" not in failed.text
    assert env.telegram.codes == []

    limited = request_code(env.client)
    assert limited.status_code == 429

    env.telegram.fail = False
    env.clock.advance(env.settings.auth_resend_cooldown_seconds + 1)
    retried = request_code(env.client)
    assert retried.status_code == 200
    assert env.telegram.codes == ["73319"]


def test_missing_telegram_config_returns_safe_503(env):
    bad_settings = env.settings.model_copy(
        update={
            "telegram_bot_token": "super-secret-token-value",
            "telegram_admin_chat_id": "",
        }
    )
    bad_service = AuthService(bad_settings, env.telegram, clock=env.clock)
    app.dependency_overrides[get_settings] = lambda: bad_settings
    app.dependency_overrides[get_auth_service] = lambda: bad_service

    response = request_code(env.client)
    assert response.status_code == 503
    assert response.json()["detail"]["code"] == "telegram_not_configured"
    assert "super-secret-token-value" not in response.text
    assert env.telegram.codes == []


def test_secure_cookie_attributes_follow_configuration(env, monkeypatch):
    secure_settings = env.settings.model_copy(
        update={"auth_cookie_secure": True, "auth_cookie_samesite": "none"}
    )
    secure_service = AuthService(secure_settings, env.telegram, clock=env.clock)
    app.dependency_overrides[get_settings] = lambda: secure_settings
    app.dependency_overrides[get_auth_service] = lambda: secure_service
    monkeypatch.setattr(secure_service, "_generate_code", lambda: "48291")

    secure_client = TestClient(app, base_url="https://testserver")
    try:
        request_response = request_code(secure_client)
        assert request_response.status_code == 200
        request_cookie = request_response.headers.get("set-cookie", "")
        assert "Secure" in request_cookie
        assert "HttpOnly" in request_cookie
        assert "SameSite=none" in request_cookie

        verify_response = verify_code(secure_client, "48291")
        assert verify_response.status_code == 200, verify_response.text
        session_cookie = verify_response.headers.get("set-cookie", "")
        assert "ft_admin_session=" in session_cookie
        assert "Secure" in session_cookie
        assert "HttpOnly" in session_cookie
        assert "SameSite=none" in session_cookie
    finally:
        secure_client.close()


def test_logout_requires_csrf_and_invalidates_session(env, monkeypatch):
    login_response, _ = login(env, monkeypatch)
    csrf_token = login_response.json()["csrfToken"]

    no_csrf = env.client.post("/api/auth/logout")
    assert no_csrf.status_code == 403
    assert no_csrf.json()["detail"]["code"] == "csrf_failed"
    assert env.client.get("/api/auth/session").json()["authenticated"] is True

    wrong_csrf = env.client.post("/api/auth/logout", headers={"X-CSRF-Token": "wrong"})
    assert wrong_csrf.status_code == 403
    assert env.client.get("/api/auth/session").json()["authenticated"] is True

    logged_out = env.client.post("/api/auth/logout", headers={"X-CSRF-Token": csrf_token})
    assert logged_out.status_code == 200
    assert env.client.get("/api/auth/session").json()["authenticated"] is False
    assert env.client.get("/api/admin/publications").status_code == 401
    assert env.client.post(
        "/api/admin/publications",
        json=publication_payload(),
        headers={"X-CSRF-Token": csrf_token},
    ).status_code == 401


def test_session_expires(env, monkeypatch):
    login_response, _ = login(env, monkeypatch)
    csrf_token = login_response.json()["csrfToken"]
    env.clock.advance(env.settings.auth_session_ttl_seconds + 1)

    assert env.client.get("/api/auth/session").json()["authenticated"] is False
    assert env.client.get("/api/admin/publications").status_code == 401
    assert env.client.post(
        "/api/admin/publications",
        json=publication_payload(),
        headers={"X-CSRF-Token": csrf_token},
    ).status_code == 401


def test_sessions_are_invalid_after_service_restart(env, monkeypatch):
    login(env, monkeypatch)
    session_id = env.client.cookies.get("ft_admin_session")
    assert session_id

    restarted = AuthService(env.settings, env.telegram, clock=env.clock)
    assert restarted.get_session(session_id) is None


def test_admin_crud_requires_session_and_csrf(env, monkeypatch):
    login_response, _ = login(env, monkeypatch)
    csrf_token = login_response.json()["csrfToken"]
    headers = {"X-CSRF-Token": csrf_token}

    missing_csrf = env.client.post("/api/admin/publications", json=publication_payload())
    assert missing_csrf.status_code == 403
    assert missing_csrf.json()["detail"]["code"] == "csrf_failed"

    type_response = env.client.post(
        "/api/admin/publication-types",
        json={"name": "Тестовый тип", "color": "#ffd66a"},
        headers=headers,
    )
    assert type_response.status_code == 201
    type_id = type_response.json()["id"]
    payload = publication_payload(type_id=type_id)

    created = env.client.post("/api/admin/publications", json=payload, headers=headers)
    assert created.status_code == 201
    publication = created.json()
    publication_id = publication["id"]
    assert publication["title"] == "Тестовая публикация"
    assert publication["type"] == "Тестовый тип"
    assert publication["typeColor"] == "#ffd66a"

    public_list = env.client.get("/api/publications")
    assert public_list.status_code == 200
    assert any(item["id"] == publication_id for item in public_list.json())

    update_payload = publication_payload(type_id=type_id, title="Обновлённая публикация")
    assert env.client.put(
        f"/api/admin/publications/{publication_id}",
        json=update_payload,
    ).status_code == 403
    updated = env.client.put(
        f"/api/admin/publications/{publication_id}",
        json=update_payload,
        headers=headers,
    )
    assert updated.status_code == 200
    assert updated.json()["title"] == "Обновлённая публикация"

    assert env.client.delete(f"/api/admin/publications/{publication_id}").status_code == 403
    deleted = env.client.delete(f"/api/admin/publications/{publication_id}", headers=headers)
    assert deleted.status_code == 204
    assert all(item["id"] != publication_id for item in env.client.get("/api/publications").json())


def test_public_endpoints_remain_accessible_without_auth(env):
    with env.session_factory() as session:
        publication_type = PublicationType(name="Пост", color="#ffd66a")
        session.add(publication_type)
        session.flush()
        session.add(
            Publication(
                image_url="/images/publications/cover-01.svg",
                preheader_text="telegram.org",
                type_id=publication_type.id,
                platform="Telegram",
                title="Публичная публикация",
                link_text="Читать пост",
                url="https://example.com/post",
            )
        )
        session.commit()

    home = env.client.get("/api/home")
    assert home.status_code == 200
    assert home.json()["hero"]["heading"] == ["Всё о моих проектах", "планах"]
    assert home.json()["hero"]["action"]["href"] == "#publications"

    publications = env.client.get("/api/publications")
    assert publications.status_code == 200
    assert [item["title"] for item in publications.json()] == ["Публичная публикация"]
    assert env.client.get("/api/admin/publications").status_code == 401


def test_no_codes_tokens_or_session_ids_in_responses_and_logs(env, monkeypatch, caplog):
    caplog.set_level(logging.DEBUG)
    code = "48291"
    set_code_sequence(monkeypatch, env, [code])

    request_response = request_code(env.client)
    verify_response = verify_code(env.client, code)
    session_id = env.client.cookies.get("ft_admin_session")
    csrf_token = verify_response.json()["csrfToken"]
    logout_response = env.client.post("/api/auth/logout", headers={"X-CSRF-Token": csrf_token})

    assert session_id
    all_responses = [request_response.text, verify_response.text, logout_response.text]
    for response_text in all_responses:
        assert code not in response_text
        assert env.settings.telegram_bot_token not in response_text
        assert session_id not in response_text

    log_text = caplog.text
    assert code not in log_text
    assert env.settings.telegram_bot_token not in log_text
    assert session_id not in log_text


def test_cors_preflight_allows_admin_headers(env):
    response = env.client.options(
        "/api/admin/publications",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type,x-csrf-token",
        },
    )
    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == "http://localhost:3000"
    assert response.headers.get("access-control-allow-credentials") == "true"
    assert "x-csrf-token" in response.headers.get("access-control-allow-headers", "").lower()
