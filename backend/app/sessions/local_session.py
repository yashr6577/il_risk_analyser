"""
Local in-memory session storage for development.

Uses a simple dictionary to store session state. Data is lost on restart.
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any, Optional

logger = logging.getLogger(__name__)


class LocalSessionStore:
    """In-memory session store for local development."""

    def __init__(self) -> None:
        self._sessions: dict[str, dict[str, Any]] = {}
        logger.info("Local in-memory session store initialized")

    async def create_session(
        self,
        session_id: str,
        user_id: str,
        report_text: str,
        report_chunks: list[str],
        analysis: str,
        filename: str = "",
    ) -> dict[str, Any]:
        """
        Create a new session with report data and analysis.

        Args:
            session_id: Unique session identifier.
            user_id: User who created the session.
            report_text: Full extracted report text.
            report_chunks: Chunked report text for retrieval.
            analysis: Generated risk analysis.
            filename: Original filename.

        Returns:
            Created session data.
        """
        session_data = {
            "session_id": session_id,
            "user_id": user_id,
            "report_text": report_text,
            "report_chunks": report_chunks,
            "analysis": analysis,
            "filename": filename,
            "chat_history": [],
            "created_at": datetime.utcnow().isoformat(),
            "updated_at": datetime.utcnow().isoformat(),
        }
        self._sessions[session_id] = session_data
        logger.info(
            "Local session created: id=%s, user=%s, chunks=%d",
            session_id, user_id, len(report_chunks),
        )
        return session_data

    async def get_session(self, session_id: str) -> Optional[dict[str, Any]]:
        """
        Retrieve a session by ID.

        Args:
            session_id: Unique session identifier.

        Returns:
            Session data dict or None if not found.
        """
        session = self._sessions.get(session_id)
        if session is None:
            logger.warning("Local session '%s' not found", session_id)
        return session

    async def update_session(
        self, session_id: str, updates: dict[str, Any]
    ) -> Optional[dict[str, Any]]:
        """
        Update fields in an existing session.

        Args:
            session_id: Unique session identifier.
            updates: Dictionary of fields to update.

        Returns:
            Updated session data or None if not found.
        """
        session = self._sessions.get(session_id)
        if session is None:
            logger.warning("Cannot update: session '%s' not found", session_id)
            return None

        session.update(updates)
        session["updated_at"] = datetime.utcnow().isoformat()
        logger.info("Local session '%s' updated", session_id)
        return session

    async def add_chat_message(
        self, session_id: str, role: str, content: str
    ) -> None:
        """
        Append a message to the session chat history.

        Args:
            session_id: Session to update.
            role: Message role ('user' or 'assistant').
            content: Message content.
        """
        session = self._sessions.get(session_id)
        if session is None:
            logger.warning("Cannot add message: session '%s' not found", session_id)
            return

        session["chat_history"].append({
            "role": role,
            "content": content,
            "timestamp": datetime.utcnow().isoformat(),
        })
        session["updated_at"] = datetime.utcnow().isoformat()

    async def delete_session(self, session_id: str) -> bool:
        """
        Delete a session.

        Args:
            session_id: Session to delete.

        Returns:
            True if deleted, False if not found.
        """
        if session_id in self._sessions:
            del self._sessions[session_id]
            logger.info("Local session '%s' deleted", session_id)
            return True
        return False

    async def list_sessions(self, user_id: str) -> list[dict[str, Any]]:
        """
        List all sessions for a user.

        Args:
            user_id: User identifier.

        Returns:
            List of session data dicts (without full report text for brevity).
        """
        results = []
        for session in self._sessions.values():
            if session.get("user_id") == user_id:
                # Return summary without large fields
                results.append({
                    "session_id": session["session_id"],
                    "user_id": session["user_id"],
                    "filename": session.get("filename", ""),
                    "created_at": session["created_at"],
                    "updated_at": session["updated_at"],
                })
        return sorted(results, key=lambda x: x["created_at"], reverse=True)
