"""
Firestore service for production session persistence.

Provides CRUD operations for risk analysis sessions in Firestore.
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any, Optional

logger = logging.getLogger(__name__)


class FirestoreService:
    """Manages Firestore operations for session persistence."""

    def __init__(self, project_id: str, collection_name: str = "risk_sessions") -> None:
        self.project_id = project_id
        self.collection_name = collection_name
        self._client = None

    @property
    def client(self):
        """Lazy-initialize Firestore client."""
        if self._client is None:
            try:
                from google.cloud import firestore
                self._client = firestore.AsyncClient(project=self.project_id)
                logger.info("Firestore client initialized for project '%s'", self.project_id)
            except Exception as e:
                logger.error("Failed to initialize Firestore client: %s", str(e))
                raise
        return self._client

    async def save_session(self, session_id: str, data: dict[str, Any]) -> None:
        """
        Save or update a session document in Firestore.

        Args:
            session_id: Unique session identifier.
            data: Session data to persist.
        """
        try:
            doc_ref = self.client.collection(self.collection_name).document(session_id)
            data["updated_at"] = datetime.utcnow().isoformat()
            await doc_ref.set(data, merge=True)
            logger.info("Session '%s' saved to Firestore", session_id)
        except Exception as e:
            logger.error("Failed to save session '%s': %s", session_id, str(e))
            raise

    async def get_session(self, session_id: str) -> Optional[dict[str, Any]]:
        """
        Retrieve a session document from Firestore.

        Args:
            session_id: Unique session identifier.

        Returns:
            Session data dict or None if not found.
        """
        try:
            doc_ref = self.client.collection(self.collection_name).document(session_id)
            doc = await doc_ref.get()
            if doc.exists:
                logger.info("Session '%s' retrieved from Firestore", session_id)
                return doc.to_dict()
            logger.warning("Session '%s' not found in Firestore", session_id)
            return None
        except Exception as e:
            logger.error("Failed to get session '%s': %s", session_id, str(e))
            raise

    async def delete_session(self, session_id: str) -> None:
        """
        Delete a session document from Firestore.

        Args:
            session_id: Unique session identifier.
        """
        try:
            doc_ref = self.client.collection(self.collection_name).document(session_id)
            await doc_ref.delete()
            logger.info("Session '%s' deleted from Firestore", session_id)
        except Exception as e:
            logger.error("Failed to delete session '%s': %s", session_id, str(e))
            raise

    async def update_session_field(
        self, session_id: str, field: str, value: Any
    ) -> None:
        """
        Update a specific field in a session document.

        Args:
            session_id: Unique session identifier.
            field: Field name to update.
            value: New value for the field.
        """
        try:
            doc_ref = self.client.collection(self.collection_name).document(session_id)
            await doc_ref.update({
                field: value,
                "updated_at": datetime.utcnow().isoformat(),
            })
            logger.info("Session '%s' field '%s' updated", session_id, field)
        except Exception as e:
            logger.error(
                "Failed to update field '%s' on session '%s': %s",
                field, session_id, str(e),
            )
            raise

    async def list_sessions(
        self, user_id: str, limit: int = 50
    ) -> list[dict[str, Any]]:
        """
        List sessions for a specific user.

        Args:
            user_id: User identifier.
            limit: Maximum number of sessions to return.

        Returns:
            List of session data dicts.
        """
        try:
            query = (
                self.client.collection(self.collection_name)
                .where("user_id", "==", user_id)
                .order_by("created_at", direction="DESCENDING")
                .limit(limit)
            )
            docs = query.stream()
            sessions = []
            async for doc in docs:
                session = doc.to_dict()
                session["session_id"] = doc.id
                sessions.append(session)
            logger.info("Retrieved %d sessions for user '%s'", len(sessions), user_id)
            return sessions
        except Exception as e:
            logger.error("Failed to list sessions for user '%s': %s", user_id, str(e))
            raise
