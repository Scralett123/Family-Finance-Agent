# src/presentation/api/v1/auth.py
"""Authentication endpoints — signatures only; full implementation in Sprint 1."""

from fastapi import APIRouter, status

from src.presentation.schemas.auth_schemas import (
    LoginRequest,
    RefreshRequest,
    SingleFamilyLoginRequest,
    TokenResponse,
)

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse, status_code=status.HTTP_200_OK)
async def login(request: LoginRequest) -> TokenResponse:
    """Authenticate with email + password (multi_tenant mode)."""
    raise NotImplementedError("login: full implementation in Sprint 1 Task 1.1")


@router.post(
    "/single-family-login",
    response_model=TokenResponse,
    status_code=status.HTTP_200_OK,
)
async def single_family_login(request: SingleFamilyLoginRequest) -> TokenResponse:
    """Simplified login for single_family deployment mode."""
    raise NotImplementedError("single_family_login: full implementation in Sprint 1 Task 1.1")


@router.post("/refresh", response_model=TokenResponse, status_code=status.HTTP_200_OK)
async def refresh(request: RefreshRequest) -> TokenResponse:
    """Exchange a valid refresh token for a new token pair."""
    raise NotImplementedError("refresh: full implementation in Sprint 1 Task 1.1")


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout() -> None:
    """Revoke the current session's refresh token."""
    raise NotImplementedError("logout: full implementation in Sprint 1 Task 1.1")
