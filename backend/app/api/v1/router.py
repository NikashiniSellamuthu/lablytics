"""Aggregate v1 API router."""
from fastapi import APIRouter

from app.api.v1 import admin, auth, extraction, reports, results, user

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(user.router)
api_router.include_router(reports.router)
api_router.include_router(extraction.router)
api_router.include_router(results.router)
api_router.include_router(admin.router)
