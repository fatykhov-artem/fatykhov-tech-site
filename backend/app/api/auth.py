from fastapi import APIRouter, Depends, Request, Response

from app.api.auth_dependencies import AuthServiceDep, require_admin_write, to_http_error
from app.core.config import Settings, get_settings
from app.schemas.auth import AuthRequestBody, VerifyRequestBody
from app.services.admin_auth import (
    ADMIN_SESSION_COOKIE,
    AUTH_REQUEST_COOKIE,
    AuthError,
)

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _cookie_options(settings: Settings) -> dict[str, object]:
    return {
        "httponly": True,
        "secure": settings.auth_cookie_secure,
        "samesite": settings.auth_cookie_samesite,
    }


@router.post("/request", summary="Request a one-time Telegram login code")
def request_code(
    request: Request,
    response: Response,
    service: AuthServiceDep,
    settings: Settings = Depends(get_settings),
    payload: AuthRequestBody | None = None,
) -> dict[str, object]:
    try:
        result = service.request_code(
            request.cookies.get(AUTH_REQUEST_COOKIE),
            resend=payload.resend if payload is not None else False,
        )
    except AuthError as exc:
        raise to_http_error(exc) from None

    max_age = max(
        settings.auth_code_ttl_seconds,
        settings.auth_resend_cooldown_seconds,
        60,
    )
    response.set_cookie(
        key=AUTH_REQUEST_COOKIE,
        value=result.request_id,
        max_age=max_age,
        path="/api/auth",
        **_cookie_options(settings),
    )
    return {
        "status": result.status,
        "expiresIn": result.expires_in,
        "retryAfter": result.retry_after,
    }


@router.post("/verify", summary="Verify the one-time Telegram login code")
def verify_code(
    request: Request,
    response: Response,
    payload: VerifyRequestBody,
    service: AuthServiceDep,
    settings: Settings = Depends(get_settings),
) -> dict[str, object]:
    try:
        result = service.verify_code(payload.code, request.cookies.get(AUTH_REQUEST_COOKIE))
    except AuthError as exc:
        raise to_http_error(exc) from None

    response.set_cookie(
        key=ADMIN_SESSION_COOKIE,
        value=result.session_id,
        max_age=result.expires_in,
        path="/",
        **_cookie_options(settings),
    )
    response.delete_cookie(
        key=AUTH_REQUEST_COOKIE,
        path="/api/auth",
        **_cookie_options(settings),
    )
    return {
        "status": "ok",
        "csrfToken": result.csrf_token,
        "expiresIn": result.expires_in,
    }


@router.get("/session", summary="Check the administrator session")
def session_status(
    request: Request,
    service: AuthServiceDep,
) -> dict[str, object]:
    session = service.get_session(request.cookies.get(ADMIN_SESSION_COOKIE))
    if session is None:
        return {"authenticated": False, "csrfToken": None, "expiresIn": None}
    return {
        "authenticated": True,
        "csrfToken": session.csrf_token,
        "expiresIn": session.expires_in,
    }


@router.post("/logout", summary="Terminate the administrator session")
def logout(
    request: Request,
    response: Response,
    service: AuthServiceDep,
    _: object = Depends(require_admin_write),
    settings: Settings = Depends(get_settings),
) -> dict[str, str]:
    service.logout(request.cookies.get(ADMIN_SESSION_COOKIE))
    response.delete_cookie(
        key=ADMIN_SESSION_COOKIE,
        path="/",
        **_cookie_options(settings),
    )
    return {"status": "ok"}
