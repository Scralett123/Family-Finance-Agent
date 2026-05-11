# src/core/exceptions.py
"""Custom exception hierarchy for the application."""


class AppError(Exception):
    """Base for all application errors."""

    status_code: int = 500
    error_code: str = "INTERNAL_ERROR"

    def __init__(self, message: str = "Internal server error") -> None:
        super().__init__(message)
        self.message = message


class DomainError(AppError):
    """Business rule violation."""

    status_code = 400
    error_code = "DOMAIN_ERROR"


class AuthError(AppError):
    """Authentication failure."""

    status_code = 401
    error_code = "AUTH_ERROR"


class PermissionError(AppError):  # noqa: A001
    """Authorisation failure."""

    status_code = 403
    error_code = "PERMISSION_ERROR"


class NotFoundError(AppError):
    """Resource not found."""

    status_code = 404
    error_code = "NOT_FOUND"


class ConflictError(AppError):
    """Duplicate or conflicting resource."""

    status_code = 409
    error_code = "CONFLICT"


class ServiceUnavailableError(AppError):
    """External service failed without a fallback."""

    status_code = 503
    error_code = "SERVICE_UNAVAILABLE"


class LLMServiceError(ServiceUnavailableError):
    """LLM provider request failed."""

    error_code = "LLM_SERVICE_ERROR"


class VLMServiceError(ServiceUnavailableError):
    """VLM provider request failed."""

    error_code = "VLM_SERVICE_ERROR"
