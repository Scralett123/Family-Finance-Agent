# src/infrastructure/auth/jwt_service.py
"""JWT encoding and decoding utilities."""

from datetime import UTC, datetime, timedelta
from uuid import UUID

from jose import jwt
from pydantic import BaseModel, ConfigDict

from src.infrastructure.config import settings

_ISSUER = "ffa-backend"
_AUDIENCE = "ffa-frontend"


class TokenPayload(BaseModel):
    """Decoded JWT claims embedded in every access token."""

    model_config = ConfigDict(frozen=True)

    sub: str
    family_id: str
    role: str
    deployment_mode: str
    jti: str
    iat: int
    exp: int


def create_access_token(
    user_id: UUID,
    family_id: UUID,
    role: str,
    jti: UUID,
) -> str:
    """Return a signed JWT access token."""
    now = datetime.now(UTC)
    expire = now + timedelta(minutes=settings.jwt_access_token_expire_minutes)
    claims = {
        "sub": str(user_id),
        "family_id": str(family_id),
        "role": role,
        "deployment_mode": settings.deployment_mode,
        "jti": str(jti),
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
        "iss": _ISSUER,
        "aud": _AUDIENCE,
    }
    return jwt.encode(claims, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def create_refresh_token(user_id: UUID, jti: UUID) -> str:
    """Return a signed JWT refresh token (no family_id/role — looked up on use)."""
    now = datetime.now(UTC)
    expire = now + timedelta(days=settings.jwt_refresh_token_expire_days)
    claims = {
        "sub": str(user_id),
        "jti": str(jti),
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
        "iss": _ISSUER,
        "aud": _AUDIENCE,
    }
    return jwt.encode(claims, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def decode_token(token: str) -> TokenPayload:
    """Decode and validate an access token; raise JWTError on any failure."""
    raw = jwt.decode(
        token,
        settings.jwt_secret_key,
        algorithms=[settings.jwt_algorithm],
        issuer=_ISSUER,
        audience=_AUDIENCE,
    )
    return TokenPayload(**raw)
