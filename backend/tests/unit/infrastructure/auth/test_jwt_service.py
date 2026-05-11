# tests/unit/infrastructure/auth/test_jwt_service.py
"""Unit tests for JWT encoding/decoding utilities."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from jose import JWTError, jwt

from src.infrastructure.auth.jwt_service import (
    _AUDIENCE,
    _ISSUER,
    create_access_token,
    create_refresh_token,
    decode_token,
)
from src.infrastructure.config import settings


def _make_ids() -> tuple:
    return uuid4(), uuid4(), uuid4()


class TestCreateAccessToken:
    def test_roundtrip_returns_correct_payload(self) -> None:
        user_id, family_id, jti = _make_ids()
        token = create_access_token(user_id, family_id, "owner", jti)
        payload = decode_token(token)

        assert payload.sub == str(user_id)
        assert payload.family_id == str(family_id)
        assert payload.role == "owner"
        assert payload.jti == str(jti)

    def test_token_contains_iss_and_aud(self) -> None:
        user_id, family_id, jti = _make_ids()
        token = create_access_token(user_id, family_id, "member", jti)
        raw = jwt.get_unverified_claims(token)

        assert raw["iss"] == _ISSUER
        assert raw["aud"] == _AUDIENCE

    def test_deployment_mode_embedded(self) -> None:
        user_id, family_id, jti = _make_ids()
        token = create_access_token(user_id, family_id, "owner", jti)
        payload = decode_token(token)

        assert payload.deployment_mode == settings.deployment_mode


class TestDecodeToken:
    def test_expired_token_raises_jwt_error(self) -> None:
        user_id, family_id, jti = _make_ids()
        past = datetime.now(UTC) - timedelta(hours=2)
        claims = {
            "sub": str(user_id),
            "family_id": str(family_id),
            "role": "owner",
            "deployment_mode": "single_family",
            "jti": str(jti),
            "iat": int((past - timedelta(hours=1)).timestamp()),
            "exp": int(past.timestamp()),
            "iss": _ISSUER,
            "aud": _AUDIENCE,
        }
        expired_token = jwt.encode(
            claims, settings.jwt_secret_key, algorithm=settings.jwt_algorithm
        )

        with pytest.raises(JWTError):
            decode_token(expired_token)

    def test_wrong_secret_raises_jwt_error(self) -> None:
        user_id, family_id, jti = _make_ids()
        token = jwt.encode(
            {
                "sub": str(user_id),
                "family_id": str(family_id),
                "role": "owner",
                "deployment_mode": "single_family",
                "jti": str(jti),
                "iat": int(datetime.now(UTC).timestamp()),
                "exp": int((datetime.now(UTC) + timedelta(hours=1)).timestamp()),
                "iss": _ISSUER,
                "aud": _AUDIENCE,
            },
            "wrong-secret",
            algorithm=settings.jwt_algorithm,
        )

        with pytest.raises(JWTError):
            decode_token(token)

    def test_wrong_issuer_raises_jwt_error(self) -> None:
        user_id, family_id, jti = _make_ids()
        claims = {
            "sub": str(user_id),
            "family_id": str(family_id),
            "role": "owner",
            "deployment_mode": "single_family",
            "jti": str(jti),
            "iat": int(datetime.now(UTC).timestamp()),
            "exp": int((datetime.now(UTC) + timedelta(hours=1)).timestamp()),
            "iss": "other-service",
            "aud": _AUDIENCE,
        }
        token = jwt.encode(claims, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)

        with pytest.raises(JWTError):
            decode_token(token)


class TestCreateRefreshToken:
    def test_refresh_token_is_decodable(self) -> None:
        user_id, jti = uuid4(), uuid4()
        token = create_refresh_token(user_id, jti)
        raw = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
            issuer=_ISSUER,
            audience=_AUDIENCE,
        )

        assert raw["sub"] == str(user_id)
        assert raw["jti"] == str(jti)
        assert "family_id" not in raw
