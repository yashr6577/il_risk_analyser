"""
Application configuration using Pydantic Settings.

Loads environment variables for local and production modes.
Automatically detects environment and configures services accordingly.
"""

from __future__ import annotations

import os
from enum import Enum
from functools import lru_cache
from typing import Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


class Environment(str, Enum):
    """Application environment modes."""
    LOCAL = "local"
    PROD = "prod"


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── Environment ──────────────────────────────────────────────────────
    env: Environment = Environment.LOCAL
    debug: bool = False

    # ── Google Cloud ─────────────────────────────────────────────────────
    project_id: Optional[str] = None
    google_api_key: Optional[str] = None

    # ── Vertex AI / GenAI Client Configuration ───────────────────────────
    google_genai_use_vertexai: bool = False
    google_cloud_project: Optional[str] = None
    google_cloud_location: Optional[str] = "us-central1"
    
    # ── Vertex Sessions (Agent Engine) ───────────────────────────────────
    use_vertex_sessions: bool = False
    agent_engine_id: Optional[str] = None

    # ── Firebase / Firestore Configuration ───────────────────────────────
    use_firebase_sessions: bool = False
    firestore_collection: str = "risk_sessions"
    firestore_sessions_collection: Optional[str] = None
    firebase_database_id: Optional[str] = None
    firebase_service_account_path: Optional[str] = None
    firebase_project_id: Optional[str] = None
    firebase_client_email: Optional[str] = None
    firebase_private_key: Optional[str] = None

    # ── Gemini Models ────────────────────────────────────────────────────
    gemini_analysis_model: str = "gemini-2.5-pro"
    gemini_chat_model: str = "gemini-2.5-flash"

    # ── Server ───────────────────────────────────────────────────────────
    host: str = "0.0.0.0"
    port: int = 8080
    allowed_origins: str = "http://localhost:3000,http://localhost:8080"

    # ── Upload Limits ────────────────────────────────────────────────────
    max_file_size_mb: int = 50
    allowed_file_types: str = "application/pdf,text/plain"

    # ── Chunking ─────────────────────────────────────────────────────────
    chunk_size: int = 1000
    chunk_overlap: int = 200
    top_k_chunks: int = 5

    # ── Derived Properties ───────────────────────────────────────────────
    @property
    def is_production(self) -> bool:
        """Check if running in production mode."""
        return self.env == Environment.PROD

    @property
    def max_file_size_bytes(self) -> int:
        """Maximum file size in bytes."""
        return self.max_file_size_mb * 1024 * 1024

    @property
    def allowed_file_types_list(self) -> list[str]:
        """List of allowed MIME types."""
        return [t.strip() for t in self.allowed_file_types.split(",")]

    @property
    def allowed_origins_list(self) -> list[str]:
        """List of allowed CORS origins."""
        return [o.strip() for o in self.allowed_origins.split(",")]


@lru_cache()
def get_settings() -> Settings:
    """Get cached application settings singleton."""
    return Settings()
