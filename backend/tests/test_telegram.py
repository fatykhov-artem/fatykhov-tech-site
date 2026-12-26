import json
import urllib.error

import pytest

from app.core.config import Settings
from app.services.telegram import (
    TelegramClient,
    TelegramSendError,
    build_auth_message,
    build_auth_reply_markup,
)

EXPECTED_HTML_MESSAGE = (
    "<b>🔑 Подтверждение входа</b>\n"
    "<i>Fatykhov Tech • Admin Panel</i>\n"
    "\n"
    "Ваш одноразовый код доступа:\n"
    "\n"
    "<code>48291</code>\n"
    "\n"
    "⏳ Истекает через <b>30 секунд.</b>\n"
    "\n"
    "<i>Этот код предназначен только для вас.</i>"
)


def telegram_settings() -> Settings:
    return Settings(
        _env_file=None,
        telegram_bot_token="123456:test-bot-token-secret",
        telegram_admin_chat_id="987654321",
        telegram_api_base_url="https://api.telegram.org",
    )


class FakeResponse:
    def __init__(self, payload: dict) -> None:
        self._body = json.dumps(payload).encode("utf-8")

    def read(self) -> bytes:
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *_args) -> bool:
        return False


def test_html_auth_message_template_and_copy_button():
    message = build_auth_message("48291", 30)

    assert message == EXPECTED_HTML_MESSAGE
    assert "```" not in message
    assert build_auth_reply_markup("48291") == {
        "inline_keyboard": [
            [
                {
                    "text": "Скопировать код",
                    "copy_text": {"text": "48291"},
                }
            ]
        ]
    }


def test_telegram_client_sends_html_template_for_initial_and_resend(monkeypatch):
    captured = []

    def fake_urlopen(request, timeout):
        captured.append(
            {
                "url": request.full_url,
                "timeout": timeout,
                "payload": json.loads(request.data.decode("utf-8")),
                "headers": dict(request.header_items()),
            }
        )
        return FakeResponse({"ok": True, "result": {"message_id": len(captured)}})

    monkeypatch.setattr("app.services.telegram.urllib.request.urlopen", fake_urlopen)

    client = TelegramClient(telegram_settings())
    client.send_auth_code("48291")
    client.send_auth_code("73105")

    assert len(captured) == 2
    for item in captured:
        assert item["url"] == "https://api.telegram.org/bot123456:test-bot-token-secret/sendMessage"
        assert item["timeout"] == 10.0
        assert item["payload"]["chat_id"] == "987654321"
        assert item["payload"]["parse_mode"] == "HTML"
        assert item["headers"].get("Content-type") == "application/json"

    assert captured[0]["payload"]["text"] == build_auth_message("48291", 30)
    assert captured[1]["payload"]["text"] == build_auth_message("73105", 30)
    assert captured[0]["payload"]["reply_markup"] == build_auth_reply_markup("48291")
    assert captured[1]["payload"]["reply_markup"] == build_auth_reply_markup("73105")


def test_telegram_client_hides_token_on_errors(monkeypatch):
    def failing_urlopen(_request, timeout):
        raise urllib.error.URLError("network failure for token 123456:test-bot-token-secret")

    monkeypatch.setattr("app.services.telegram.urllib.request.urlopen", failing_urlopen)

    client = TelegramClient(telegram_settings())
    with pytest.raises(TelegramSendError) as exc_info:
        client.send_auth_code("48291")

    assert "test-bot-token-secret" not in str(exc_info.value)
    assert exc_info.value.__cause__ is None
    assert exc_info.value.__context__ is None
