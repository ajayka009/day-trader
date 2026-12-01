"""API errors: each carries one code and HTTP status from the table in API.md section 6.

The API layer turns them into `{"code", "title", "detail", "field"}` responses (API.md section 1).
"""

from __future__ import annotations

from typing import ClassVar

from tc.core.errors import TcError


class ApiError(TcError):
    code: ClassVar[str] = "internal"
    status: ClassVar[int] = 500
    title: ClassVar[str] = "Internal error"

    def __init__(self, detail: str = "", *, field: str | None = None) -> None:
        super().__init__(detail or self.title)
        self.detail = detail
        self.field = field


class UnauthenticatedError(ApiError):
    code = "unauthenticated"
    status = 401
    title = "Sign-in required"


class ReauthRequiredError(ApiError):
    code = "reauth_required"
    status = 401
    title = "Sign in again to do this"


class ForbiddenError(ApiError):
    code = "forbidden"
    status = 403
    title = "Your role does not allow this"


class NotFoundError(ApiError):
    code = "not_found"
    status = 404
    title = "Not found"


class ValidationFailedError(ApiError):
    code = "validation_failed"
    status = 422
    title = "Invalid request"


class InternalError(ApiError):
    """Something the server could not do, such as fetching the identity provider's signing keys."""
