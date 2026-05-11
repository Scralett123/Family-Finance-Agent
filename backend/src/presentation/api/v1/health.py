# src/presentation/api/v1/health.py
"""Health-check endpoint."""

from fastapi import APIRouter
from fastapi.responses import JSONResponse

router = APIRouter(tags=["health"])


@router.get("/health")
async def health() -> JSONResponse:
    return JSONResponse(content={"status": "ok", "version": "0.1.0"})
