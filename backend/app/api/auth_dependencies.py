from typing import Annotated

from fastapi import Depends, Header, HTTPException, Request

from app.services.admin_auth import (
    ADMIN_SESSION_COOKIE,
    AdminSessionInfo,
    AuthError,
    AuthService,
    UnauthorizedError,
    get_auth_service,
)

AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]


def to_http_error(exc: AuthError) -> HTTPException:
    detail: dict[str, object] = {"code": exc.code, "message": exc.message}
    if exc.retry_after is not None:
        detail["retryAfter"] = exc.retry_after
    if exc.attempts_left is not None:
        detail["attemptsLeft"] = exc.attempts_left

    headers = {"Retry-After": str(exc.retry_after)} if exc.retry_after is not None else None
    return HTTPException(status_code=exc.status_code, detail=detail, headers=headers)


def require_admin_session(
    request: Request,
    service: AuthServiceDep,
) -> AdminSessionInfo:
    session = service.get_session(request.cookies.get(ADMIN_SESSION_COOKIE))
    if session is None:
        raise to_http_error(UnauthorizedError())
    return session


def require_admin_write(
    request: Request,
    service: AuthServiceDep,
    x_csrf_token: Annotated[str | None, Header(alias="X-CSRF-Token")] = None,
) -> AdminSessionInfo:
    try:
        return service.authorize_session(
            request.cookies.get(ADMIN_SESSION_COOKIE),
            x_csrf_token,
        )
    except AuthError as exc:
        raise to_http_error(exc) from None
