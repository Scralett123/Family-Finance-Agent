# src/presentation/schemas/auth_schemas.py
"""Request/response schemas for authentication endpoints."""

from pydantic import BaseModel, ConfigDict


class LoginRequest(BaseModel):
    model_config = ConfigDict(frozen=True)

    # EmailStr requires email-validator; full validation added in Sprint 1 Task 1.1
    email: str
    password: str


class SingleFamilyLoginRequest(BaseModel):
    model_config = ConfigDict(frozen=True)

    pin: str | None = None


class RefreshRequest(BaseModel):
    model_config = ConfigDict(frozen=True)

    refresh_token: str


class TokenResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
