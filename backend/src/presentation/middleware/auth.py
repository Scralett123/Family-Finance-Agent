# src/presentation/middleware/auth.py
"""Authentication middleware: validates Bearer JWT and populates request.state."""

from uuid import UUID

import structlog
from fastapi import status
from fastapi.responses import JSONResponse
from jose import JWTError
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.requests import Request
from starlette.responses import Response

from src.infrastructure.auth.jwt_service import decode_token

logger = structlog.get_logger(__name__)

# Paths that skip JWT validation
_PUBLIC_PATHS: frozenset[str] = frozenset(
    {
        "/api/v1/auth/login",
        "/api/v1/auth/refresh",
        "/api/v1/auth/register",
        "/api/v1/auth/single-family-login",
        "/api/v1/health",
        "/health",
        "/docs",
        "/redoc",
        "/openapi.json",
    }
)


class AuthMiddleware(BaseHTTPMiddleware):
    """Extract and validate Bearer token; set user context on request.state."""

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        if request.url.path in _PUBLIC_PATHS:
            return await call_next(request)

        auth_header = request.headers.get("Authorization", "")
        if not auth_header.startswith("Bearer "):
            return JSONResponse(
                status_code=status.HTTP_401_UNAUTHORIZED,
                content={"error_code": "MISSING_TOKEN", "message": "Authorization header required"},
                headers={"WWW-Authenticate": "Bearer"},
            )

        token = auth_header.removeprefix("Bearer ")
        try:
            payload = decode_token(token)
        except JWTError as exc:
            logger.debug("jwt_validation_failed", error=str(exc))
            return JSONResponse(
                status_code=status.HTTP_401_UNAUTHORIZED,
                content={"error_code": "INVALID_TOKEN", "message": "Token is invalid or expired"},
                headers={"WWW-Authenticate": "Bearer"},
            )

        request.state.user_id = UUID(payload.sub)
        request.state.family_id = UUID(payload.family_id)
        request.state.role = payload.role

        return await call_next(request)
