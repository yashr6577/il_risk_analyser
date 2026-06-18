"""
FastAPI application entry point.

Configures the application with:
- CORS middleware
- Structured JSON logging (Google Cloud Logging compatible)
- API router mounting
- Lifespan events for startup/shutdown
"""

from __future__ import annotations

import logging
import sys
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.endpoints import router as api_router
from app.config import get_settings

# ── Structured Logging Setup ────────────────────────────────────────────────

def setup_logging() -> None:
    """
    Configure structured JSON logging compatible with Google Cloud Logging.

    In production, logs are formatted as JSON for Cloud Logging ingestion.
    In local mode, uses human-readable format for development convenience.
    """
    settings = get_settings()

    # Root logger configuration
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)

    # Remove existing handlers
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)

    handler = logging.StreamHandler(sys.stdout)

    if settings.is_production:
        # JSON format for Cloud Logging
        try:
            from pythonjsonlogger import jsonlogger

            formatter = jsonlogger.JsonFormatter(
                fmt="%(asctime)s %(name)s %(levelname)s %(message)s",
                rename_fields={
                    "asctime": "timestamp",
                    "levelname": "severity",
                    "name": "logger",
                },
            )
        except ImportError:
            # Fallback if python-json-logger not available
            formatter = logging.Formatter(
                '{"timestamp":"%(asctime)s","severity":"%(levelname)s",'
                '"logger":"%(name)s","message":"%(message)s"}'
            )
    else:
        # Human-readable format for local development
        formatter = logging.Formatter(
            "%(asctime)s | %(levelname)-8s | %(name)-30s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )

    handler.setFormatter(formatter)
    root_logger.addHandler(handler)

    # Suppress noisy third-party loggers
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("google").setLevel(logging.WARNING)
    logging.getLogger("urllib3").setLevel(logging.WARNING)


# ── Application Lifespan ────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan handler for startup and shutdown events."""
    logger = logging.getLogger(__name__)
    settings = get_settings()

    logger.info("=" * 60)
    logger.info("Risk Report Analyzer starting...")
    logger.info("Environment: %s", settings.env.value)
    logger.info("Analysis model: %s", settings.gemini_analysis_model)
    logger.info("Chat model: %s", settings.gemini_chat_model)
    logger.info("Firestore collection: %s", settings.firestore_collection)
    logger.info("Max file size: %dMB", settings.max_file_size_mb)
    logger.info("=" * 60)

    yield

    logger.info("Risk Report Analyzer shutting down...")


# ── Application Factory ─────────────────────────────────────────────────────

def create_app() -> FastAPI:
    """
    Create and configure the FastAPI application.

    Returns:
        Configured FastAPI application instance.
    """
    # Initialize logging first
    setup_logging()

    settings = get_settings()

    app = FastAPI(
        title="Risk Report Analyzer",
        description=(
            "AI-powered risk analysis platform for Property Insurance, "
            "Motor Insurance, Claims Assessment, and Underwriting Teams. "
            "Powered by Google ADK and Gemini models."
        ),
        version="1.0.0",
        lifespan=lifespan,
        docs_url="/docs" if not settings.is_production else None,
        redoc_url="/redoc" if not settings.is_production else None,
    )

    # ── CORS Middleware ──────────────────────────────────────────────────
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["*"],
        expose_headers=["X-Session-Id"],
    )

    # ── Mount API Router ─────────────────────────────────────────────────
    app.include_router(api_router)

    return app


# ── Application Instance ────────────────────────────────────────────────────

app = create_app()
