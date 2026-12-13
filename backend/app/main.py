
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application startup and shutdown lifecycle."""

    # Startup resources will be initialized here later.
    yield

    # Database and other resources will be closed here later.


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description=(
        "Evidence-grounded intelligent invoice processing "
        "and validation platform."
    ),
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.get("/", tags=["System"])
async def root():
    return {
        "application": settings.app_name,
        "version": settings.app_version,
        "message": "VeriDoc API is running",
    }


@app.get("/health", tags=["System"])
async def health_check():
    return {
        "status": "healthy",
        "application": settings.app_name,
        "version": settings.app_version,
    }
