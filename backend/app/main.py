"""LABLYTICS FastAPI application entrypoint."""
from contextlib import asynccontextmanager
import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.constants import DISCLAIMER

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)

settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Ensure encrypted upload directory exists outside web root.
    from app.services.storage import ensure_storage_dir

    ensure_storage_dir()
    yield


app = FastAPI(
    title="LABLYTICS API",
    version="0.1.0",
    description=(
        "Lab Report Understanding & Tracking Platform API.\n\n"
        f"**SAFETY DISCLAIMER:** {DISCLAIMER}"
    ),
    openapi_url=f"{settings.API_V1_PREFIX}/openapi.json",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_security_headers(request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


@app.get("/health", tags=["Health"])
def health_check():
    return {
        "status": "ok",
        "service": "lablytics-backend",
        "disclaimer": DISCLAIMER,
    }


app.include_router(api_router, prefix=settings.API_V1_PREFIX)
