"""
Session manager factory.

Provides a unified interface for session management, automatically
selecting between local (in-memory) and production (Firestore) backends
based on the application environment configuration.
"""

from __future__ import annotations

import logging
from typing import Any, Optional

from app.config import Environment, get_settings

logger = logging.getLogger(__name__)

# Module-level singleton
_session_store = None


def get_session_store():
    """
    Get or create the session store singleton.

    Returns:
        LocalSessionStore in local mode, FirestoreSessionStore in production.
    """
    global _session_store

    if _session_store is not None:
        return _session_store

    settings = get_settings()

    if settings.use_firebase_sessions or settings.use_vertex_sessions or settings.env == Environment.PROD:
        from app.sessions.firestore_session import FirestoreSessionStore

        project_id = settings.firebase_project_id or settings.project_id
        if not project_id:
            raise ValueError("PROJECT_ID or FIREBASE_PROJECT_ID is required for Firestore sessions")

        collection = settings.firestore_sessions_collection or settings.firestore_collection

        _session_store = FirestoreSessionStore(
            project_id=project_id,
            collection_name=collection,
            database_id=settings.firebase_database_id,
            service_account_path=settings.firebase_service_account_path,
            client_email=settings.firebase_client_email,
            private_key=settings.firebase_private_key,
        )
        logger.info("Firestore session store activated")
    else:
        from app.sessions.local_session import LocalSessionStore

        _session_store = LocalSessionStore()
        logger.info("Local in-memory session store activated")

    return _session_store


class SessionManager:
    """
    Unified session management interface.

    Delegates to the appropriate backend (local or Firestore)
    and provides additional business logic like validation.
    """

    def __init__(self) -> None:
        self._store = get_session_store()

    async def create_session(
        self,
        session_id: str,
        user_id: str,
        report_text: str,
        report_chunks: list[str],
        analysis: str,
        filename: str = "",
    ) -> dict[str, Any]:
        """Create a new session with report data and analysis."""
        return await self._store.create_session(
            session_id=session_id,
            user_id=user_id,
            report_text=report_text,
            report_chunks=report_chunks,
            analysis=analysis,
            filename=filename,
        )

    async def get_session(self, session_id: str) -> Optional[dict[str, Any]]:
        """Retrieve a session by ID."""
        return await self._store.get_session(session_id)

    async def update_session(
        self, session_id: str, updates: dict[str, Any]
    ) -> Optional[dict[str, Any]]:
        """Update fields in an existing session."""
        return await self._store.update_session(session_id, updates)

    async def add_chat_message(
        self, session_id: str, role: str, content: str
    ) -> None:
        """Append a chat message to session history."""
        await self._store.add_chat_message(session_id, role, content)

    async def delete_session(self, session_id: str) -> bool:
        """Delete a session."""
        return await self._store.delete_session(session_id)

    async def get_report_chunks(self, session_id: str) -> list[str]:
        """
        Get report chunks for a session.

        Args:
            session_id: Session identifier.

        Returns:
            List of text chunks or empty list if session not found.
        """
        session = await self.get_session(session_id)
        if session is None:
            return []
        return session.get("report_chunks", [])

    async def get_analysis(self, session_id: str) -> str:
        """
        Get the stored analysis for a session.

        Args:
            session_id: Session identifier.

        Returns:
            Analysis text or empty string if not found.
        """
        session = await self.get_session(session_id)
        if session is None:
            return ""
        return session.get("analysis", "")

    async def validate_session_owner(
        self, session_id: str, user_id: str
    ) -> bool:
        """
        Validate that a user owns a session.

        Args:
            session_id: Session identifier.
            user_id: User identifier to check.

        Returns:
            True if user owns the session, False otherwise.
        """
        session = await self.get_session(session_id)
        if session is None:
            return False
        return session.get("user_id") == user_id

    async def list_sessions(self, user_id: str) -> list[dict[str, Any]]:
        """
        List all sessions for a user.

        Args:
            user_id: User identifier.

        Returns:
            List of session summaries.
        """
        return await self._store.list_sessions(user_id)
