"""
Firestore-backed session storage for production.

Persists session metadata, analysis, report chunks, and chat history
in Google Cloud Firestore for durability and scalability.
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any, Optional

logger = logging.getLogger(__name__)


class FirestoreSessionStore:
    """Firestore-backed session store for production deployments."""

    def __init__(
        self,
        project_id: str,
        collection_name: str = "risk_sessions",
        database_id: Optional[str] = None,
        service_account_path: Optional[str] = None,
        client_email: Optional[str] = None,
        private_key: Optional[str] = None,
    ) -> None:
        self.project_id = project_id
        self.collection_name = collection_name
        self.database_id = database_id
        self.service_account_path = service_account_path
        self.client_email = client_email
        self.private_key = private_key
        self._client = None
        logger.info(
            "Firestore session store configured: project=%s, collection=%s, database=%s",
            project_id, collection_name, database_id,
        )

    @property
    def client(self):
        """Lazy-initialize async Firestore client."""
        if self._client is None:
            from google.cloud import firestore

            credentials = None
            if self.service_account_path:
                from google.oauth2 import service_account
                credentials = service_account.Credentials.from_service_account_file(
                    self.service_account_path
                )
                logger.info("Firestore credentials loaded from service account path")
            elif self.client_email and self.private_key:
                from google.oauth2 import service_account
                # handle newlines in private key env var
                pk = self.private_key.replace("\\n", "\n")
                info = {
                    "type": "service_account",
                    "project_id": self.project_id,
                    "private_key": pk,
                    "client_email": self.client_email,
                    "token_uri": "https://oauth2.googleapis.com/token",
                }
                credentials = service_account.Credentials.from_service_account_info(info)
                logger.info("Firestore credentials loaded from private key and client email")

            kwargs = {"project": self.project_id}
            if credentials:
                kwargs["credentials"] = credentials
            if self.database_id:
                kwargs["database"] = self.database_id

            self._client = firestore.AsyncClient(**kwargs)
            logger.info("Firestore async client initialized")
        return self._client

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
        Create a new session document in Firestore.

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
        now = datetime.utcnow().isoformat()
        session_data = {
            "session_id": session_id,
            "user_id": user_id,
            "report_text": report_text,
            "report_chunks": report_chunks,
            "analysis": analysis,
            "filename": filename,
            "chat_history": [],
            "created_at": now,
            "updated_at": now,
        }

        doc_ref = self.client.collection(self.collection_name).document(session_id)
        await doc_ref.set(session_data)
        logger.info(
            "Firestore session created: id=%s, user=%s, chunks=%d",
            session_id, user_id, len(report_chunks),
        )
        return session_data

    async def get_session(self, session_id: str) -> Optional[dict[str, Any]]:
        """
        Retrieve a session document from Firestore.

        Args:
            session_id: Unique session identifier.

        Returns:
            Session data dict or None if not found.
        """
        doc_ref = self.client.collection(self.collection_name).document(session_id)
        doc = await doc_ref.get()

        if not doc.exists:
            logger.warning("Firestore session '%s' not found", session_id)
            return None

        data = doc.to_dict()
        logger.info("Firestore session '%s' retrieved", session_id)
        return data

    async def update_session(
        self, session_id: str, updates: dict[str, Any]
    ) -> Optional[dict[str, Any]]:
        """
        Update fields in an existing Firestore session.

        Args:
            session_id: Unique session identifier.
            updates: Dictionary of fields to update.

        Returns:
            Updated session data or None if not found.
        """
        doc_ref = self.client.collection(self.collection_name).document(session_id)
        doc = await doc_ref.get()

        if not doc.exists:
            logger.warning("Cannot update: Firestore session '%s' not found", session_id)
            return None

        updates["updated_at"] = datetime.utcnow().isoformat()
        await doc_ref.update(updates)
        logger.info("Firestore session '%s' updated", session_id)

        # Fetch and return updated document
        updated_doc = await doc_ref.get()
        return updated_doc.to_dict()

    async def add_chat_message(
        self, session_id: str, role: str, content: str
    ) -> None:
        """
        Append a message to the session chat history in Firestore.

        Uses Firestore array union for atomic append.

        Args:
            session_id: Session to update.
            role: Message role ('user' or 'assistant').
            content: Message content.
        """
        from app.config import get_settings
        settings = get_settings()
        if settings.use_vertex_sessions:
            logger.info(
                "Bypassing Firestore chat history write for session '%s' as it is handled by Vertex AI Session Service",
                session_id
            )
            return

        from google.cloud.firestore_v1 import ArrayUnion

        message = {
            "role": role,
            "content": content,
            "timestamp": datetime.utcnow().isoformat(),
        }

        doc_ref = self.client.collection(self.collection_name).document(session_id)
        await doc_ref.update({
            "chat_history": ArrayUnion([message]),
            "updated_at": datetime.utcnow().isoformat(),
        })
        logger.info("Chat message added to Firestore session '%s'", session_id)

    async def delete_session(self, session_id: str) -> bool:
        """
        Delete a session document from Firestore.

        Args:
            session_id: Session to delete.

        Returns:
            True if deleted.
        """
        doc_ref = self.client.collection(self.collection_name).document(session_id)
        await doc_ref.delete()
        logger.info("Firestore session '%s' deleted", session_id)
        return True

    async def list_sessions(self, user_id: str) -> list[dict[str, Any]]:
        """
        List all sessions for a user from Firestore.

        Args:
            user_id: User identifier.

        Returns:
            List of session summary dicts.
        """
        query = (
            self.client.collection(self.collection_name)
            .where("user_id", "==", user_id)
            .order_by("created_at", direction="DESCENDING")
            .limit(50)
        )

        results = []
        async for doc in query.stream():
            data = doc.to_dict()
            results.append({
                "session_id": data.get("session_id", doc.id),
                "user_id": data.get("user_id", ""),
                "filename": data.get("filename", ""),
                "created_at": data.get("created_at", ""),
                "updated_at": data.get("updated_at", ""),
            })

        logger.info("Listed %d Firestore sessions for user '%s'", len(results), user_id)
        return results
