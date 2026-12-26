import json
import urllib.error
import urllib.request
from html import escape
from typing import Protocol

from app.core.config import Settings


class TelegramSendError(Exception):
    pass


class TelegramSender(Protocol):
    def send_auth_code(self, code: str) -> None: ...


def build_auth_message(code: str, ttl_seconds: int) -> str:
    return (
        "<b>🔑 Подтверждение входа</b>\n"
        "<i>Fatykhov Tech • Admin Panel</i>\n"
        "\n"
        "Ваш одноразовый код доступа:\n"
        "\n"
        f"<code>{escape(code)}</code>\n"
        "\n"
        f"⏳ Истекает через <b>{ttl_seconds} секунд.</b>\n"
        "\n"
        "<i>Этот код предназначен только для вас.</i>"
    )


def build_auth_reply_markup(code: str) -> dict[str, object]:
    return {
        "inline_keyboard": [
            [
                {
                    "text": "Скопировать код",
                    "copy_text": {"text": code},
                }
            ]
        ]
    }


class TelegramClient:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def send_auth_code(self, code: str) -> None:
        token = self._settings.telegram_bot_token.strip()
        chat_id = self._settings.telegram_admin_chat_id.strip()
        payload = {
            "chat_id": chat_id,
            "text": build_auth_message(code, self._settings.auth_code_ttl_seconds),
            "parse_mode": "HTML",
            "reply_markup": build_auth_reply_markup(code),
        }
        base_url = self._settings.telegram_api_base_url.rstrip("/")
        request = urllib.request.Request(
            f"{base_url}/bot{token}/sendMessage",
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        ok = False
        try:
            with urllib.request.urlopen(
                request,
                timeout=self._settings.telegram_request_timeout_seconds,
            ) as response:
                body = json.loads(response.read().decode("utf-8"))
                ok = bool(body.get("ok"))
        except Exception:
            # Never expose the original exception: its URL contains the bot token.
            ok = False

        if not ok:
            raise TelegramSendError()
