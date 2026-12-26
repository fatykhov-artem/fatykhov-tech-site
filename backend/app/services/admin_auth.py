import hashlib
import hmac
import math
import secrets
import threading
import time
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal

from app.core.config import Settings, settings
from app.services.telegram import TelegramClient, TelegramSender

AUTH_REQUEST_COOKIE = "ft_auth_request"
ADMIN_SESSION_COOKIE = "ft_admin_session"


class AuthError(Exception):
    def __init__(
        self,
        message: str,
        *,
        code: str,
        status_code: int = 400,
        retry_after: int | None = None,
        attempts_left: int | None = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.code = code
        self.status_code = status_code
        self.retry_after = retry_after
        self.attempts_left = attempts_left


class AuthConfigError(AuthError):
    def __init__(self) -> None:
        super().__init__(
            "Telegram-бот не настроен. Проверьте конфигурацию backend.",
            code="telegram_not_configured",
            status_code=503,
        )


class AuthRateLimitedError(AuthError):
    def __init__(self, retry_after: int, message: str = "Код можно запросить повторно позже.") -> None:
        super().__init__(
            message,
            code="rate_limited",
            status_code=429,
            retry_after=max(1, retry_after),
        )


class TelegramDeliveryError(AuthError):
    def __init__(self, retry_after: int | None = None) -> None:
        super().__init__(
            "Не удалось отправить код в Telegram. Попробуйте позже.",
            code="telegram_error",
            status_code=502,
            retry_after=retry_after,
        )


class InvalidCodeError(AuthError):
    def __init__(self, attempts_left: int | None = None) -> None:
        super().__init__(
            "Неверный код.",
            code="invalid_code",
            status_code=400,
            attempts_left=attempts_left,
        )


class CodeExpiredError(AuthError):
    def __init__(self) -> None:
        super().__init__(
            "Срок действия кода истёк. Запросите новый код.",
            code="code_expired",
            status_code=400,
        )


class TooManyAttemptsError(AuthError):
    def __init__(self) -> None:
        super().__init__(
            "Превышено количество попыток ввода. Запросите новый код.",
            code="too_many_attempts",
            status_code=429,
        )


class InvalidRequestError(AuthError):
    def __init__(self) -> None:
        super().__init__(
            "Код недействителен. Запросите новый код.",
            code="invalid_request",
            status_code=400,
        )


class UnauthorizedError(AuthError):
    def __init__(self) -> None:
        super().__init__(
            "Требуется авторизация администратора.",
            code="unauthorized",
            status_code=401,
        )


class CsrfError(AuthError):
    def __init__(self) -> None:
        super().__init__(
            "Не удалось подтвердить запрос.",
            code="csrf_failed",
            status_code=403,
        )


@dataclass(frozen=True)
class RequestCodeResult:
    status: Literal["sent", "active"]
    request_id: str
    expires_in: int
    retry_after: int


@dataclass(frozen=True)
class VerifyResult:
    session_id: str
    csrf_token: str
    expires_in: int


@dataclass(frozen=True)
class AdminSessionInfo:
    csrf_token: str
    expires_in: int


@dataclass
class _Challenge:
    request_id: str
    code_hash: str
    expires_at: float
    attempts: int = 0


@dataclass(frozen=True)
class _Session:
    csrf_token: str
    expires_at: float


class AuthService:
    def __init__(
        self,
        config: Settings,
        telegram: TelegramSender,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._settings = config
        self._telegram = telegram
        self._clock = clock
        self._lock = threading.RLock()
        self._secret = secrets.token_bytes(32)
        self._challenge: _Challenge | None = None
        self._sending = False
        self._last_send_attempt: float | None = None
        self._send_attempts: deque[float] = deque()
        self._sessions: dict[str, _Session] = {}

    def request_code(self, existing_request_id: str | None, *, resend: bool) -> RequestCodeResult:
        self._ensure_configured()
        now = self._clock()

        with self._lock:
            self._prune_sessions_locked(now)
            self._prune_send_attempts_locked(now)

            if self._challenge is not None and self._challenge.expires_at <= now:
                self._challenge = None

            if (
                not resend
                and self._challenge is not None
                and existing_request_id
                and hmac.compare_digest(existing_request_id, self._challenge.request_id)
            ):
                return RequestCodeResult(
                    status="active",
                    request_id=self._challenge.request_id,
                    expires_in=max(1, math.ceil(self._challenge.expires_at - now)),
                    retry_after=self._retry_after_locked(now),
                )

            if self._sending:
                raise AuthRateLimitedError(
                    self._retry_after_locked(now) or 1,
                    "Отправка кода уже выполняется.",
                )

            retry_after = self._retry_after_locked(now)
            if retry_after > 0:
                raise AuthRateLimitedError(retry_after)

            request_id = existing_request_id or secrets.token_urlsafe(32)
            code = self._generate_code()
            code_hash = self._hash_code(code, request_id)

            self._sending = True
            self._last_send_attempt = now
            self._send_attempts.append(now)

        try:
            self._telegram.send_auth_code(code)
        except Exception:
            with self._lock:
                self._sending = False
                retry_after = self._retry_after_locked(self._clock())
            raise TelegramDeliveryError(retry_after or None) from None

        success_now = self._clock()
        with self._lock:
            self._challenge = _Challenge(
                request_id=request_id,
                code_hash=code_hash,
                expires_at=success_now + self._settings.auth_code_ttl_seconds,
            )
            self._sending = False
            retry_after = self._retry_after_locked(success_now)
            expires_in = self._settings.auth_code_ttl_seconds

        return RequestCodeResult(
            status="sent",
            request_id=request_id,
            expires_in=expires_in,
            retry_after=retry_after,
        )

    def verify_code(self, code: str, request_id: str | None) -> VerifyResult:
        now = self._clock()

        with self._lock:
            self._prune_sessions_locked(now)
            challenge = self._challenge

            if challenge is None:
                raise InvalidCodeError()

            if challenge.expires_at <= now:
                self._challenge = None
                raise CodeExpiredError()

            if not request_id or not hmac.compare_digest(request_id, challenge.request_id):
                raise InvalidRequestError()

            if challenge.attempts >= self._settings.auth_max_attempts:
                self._challenge = None
                raise TooManyAttemptsError()

            expected_hash = self._hash_code(code, challenge.request_id)
            if not hmac.compare_digest(expected_hash, challenge.code_hash):
                challenge.attempts += 1
                if challenge.attempts >= self._settings.auth_max_attempts:
                    self._challenge = None
                    raise TooManyAttemptsError()
                raise InvalidCodeError(self._settings.auth_max_attempts - challenge.attempts)

            self._challenge = None
            session_id = secrets.token_urlsafe(32)
            csrf_token = secrets.token_urlsafe(32)
            self._sessions[session_id] = _Session(
                csrf_token=csrf_token,
                expires_at=now + self._settings.auth_session_ttl_seconds,
            )
            return VerifyResult(
                session_id=session_id,
                csrf_token=csrf_token,
                expires_in=self._settings.auth_session_ttl_seconds,
            )

    def get_session(self, session_id: str | None) -> AdminSessionInfo | None:
        now = self._clock()
        with self._lock:
            self._prune_sessions_locked(now)
            session = self._get_session_locked(session_id)
            if session is None:
                return None
            return AdminSessionInfo(
                csrf_token=session.csrf_token,
                expires_in=max(1, math.ceil(session.expires_at - now)),
            )

    def authorize_session(self, session_id: str | None, csrf_token: str | None) -> AdminSessionInfo:
        now = self._clock()
        with self._lock:
            self._prune_sessions_locked(now)
            session = self._get_session_locked(session_id)
            if session is None:
                raise UnauthorizedError()
            if not csrf_token or not hmac.compare_digest(csrf_token, session.csrf_token):
                raise CsrfError()
            return AdminSessionInfo(
                csrf_token=session.csrf_token,
                expires_in=max(1, math.ceil(session.expires_at - now)),
            )

    def logout(self, session_id: str | None) -> None:
        if not session_id:
            return
        with self._lock:
            self._sessions.pop(session_id, None)

    def _ensure_configured(self) -> None:
        if not self._settings.telegram_configured:
            raise AuthConfigError()

    def _generate_code(self) -> str:
        length = self._settings.auth_code_length
        return str(secrets.randbelow(10**length)).zfill(length)

    def _hash_code(self, code: str, request_id: str) -> str:
        value = f"{request_id}:{code}".encode()
        return hmac.new(self._secret, value, hashlib.sha256).hexdigest()

    def _prune_send_attempts_locked(self, now: float) -> None:
        window_start = now - self._settings.auth_send_window_seconds
        while self._send_attempts and self._send_attempts[0] <= window_start:
            self._send_attempts.popleft()

    def _retry_after_locked(self, now: float) -> int:
        retry_after = 0
        cooldown = self._settings.auth_resend_cooldown_seconds
        if self._last_send_attempt is not None and cooldown > 0:
            remaining = self._last_send_attempt + cooldown - now
            if remaining > 0:
                retry_after = max(retry_after, math.ceil(remaining))

        window = self._settings.auth_send_window_seconds
        if len(self._send_attempts) >= self._settings.auth_max_sends_per_window:
            remaining = self._send_attempts[0] + window - now
            if remaining > 0:
                retry_after = max(retry_after, math.ceil(remaining))
        return retry_after

    def _prune_sessions_locked(self, now: float) -> None:
        expired = [key for key, session in self._sessions.items() if session.expires_at <= now]
        for key in expired:
            self._sessions.pop(key, None)

    def _get_session_locked(self, session_id: str | None) -> _Session | None:
        if not session_id:
            return None
        return self._sessions.get(session_id)


auth_service = AuthService(settings, TelegramClient(settings))


def get_auth_service() -> AuthService:
    return auth_service
