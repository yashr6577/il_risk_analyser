"""
Analysis orchestration service.

Coordinates the full report analysis pipeline:
parse → analyze → create session → return results.

Also handles chunk retrieval for chat conversations.
"""

from __future__ import annotations

import logging
import uuid
from datetime import datetime

from app.agents.agent import get_risk_agent
from app.services.report_parser import ReportParser
from app.sessions.session_manager import SessionManager

logger = logging.getLogger(__name__)


class AnalysisService:
    """Orchestrates the report analysis pipeline."""

    def __init__(self) -> None:
        self.parser = ReportParser()
        self.session_manager = SessionManager()

    async def process_report(
        self,
        file_content: bytes,
        filename: str,
        content_type: str | None,
        user_id: str,
    ) -> dict:
        """
        Process an uploaded report through the full analysis pipeline.

        Steps:
        1. Validate the uploaded file
        2. Extract text from PDF/TXT
        3. Chunk the text for retrieval
        4. Generate risk analysis via ADK agent
        5. Create session with all data
        6. Return session ID and analysis

        Args:
            file_content: Raw file bytes.
            filename: Original filename.
            content_type: MIME type of the file.
            user_id: Identifier for the uploading user.

        Returns:
            Dictionary with session_id, analysis, filename, and created_at.

        Raises:
            ValueError: If file validation or processing fails.
        """
        logger.info(
            "Processing report: filename=%s, user=%s, size=%d bytes",
            filename, user_id, len(file_content),
        )

        # Step 1: Validate file
        is_valid, error = self.parser.validate_file(
            filename=filename,
            content_type=content_type,
            file_size=len(file_content),
        )
        if not is_valid:
            logger.warning("File validation failed: %s", error)
            raise ValueError(error)

        # Step 2: Extract text
        report_text = self.parser.extract_text(file_content, filename)
        logger.info("Text extracted: %d characters", len(report_text))

        # Step 3: Chunk text
        report_chunks = self.parser.chunk_text(report_text)
        logger.info("Text chunked: %d chunks", len(report_chunks))

        # Step 4: Generate analysis via ADK agent
        session_id = str(uuid.uuid4())
        agent = get_risk_agent()

        try:
            analysis = await agent.analyze_report(
                report_text=report_text,
                session_id=session_id,
            )
        except Exception as e:
            logger.error("Agent analysis failed: %s", str(e), exc_info=True)
            raise ValueError(f"Analysis generation failed: {str(e)}") from e

        # Step 5: Create session with all data
        await self.session_manager.create_session(
            session_id=session_id,
            user_id=user_id,
            report_text=report_text,
            report_chunks=report_chunks,
            analysis=analysis,
            filename=filename,
        )
        logger.info("Session created: %s", session_id)

        # Step 6: Return results
        result = {
            "session_id": session_id,
            "analysis": analysis,
            "filename": filename,
            "created_at": datetime.utcnow().isoformat(),
        }

        logger.info(
            "Report processing completed: session=%s, analysis_length=%d",
            session_id, len(analysis),
        )
        return result

    async def get_session_data(self, session_id: str) -> dict | None:
        """
        Retrieve full session data including report chunks and analysis.

        Args:
            session_id: Session identifier.

        Returns:
            Session data dict or None if not found.
        """
        return await self.session_manager.get_session(session_id)

    async def get_report_chunks(self, session_id: str) -> list[str]:
        """Get report chunks for a session."""
        return await self.session_manager.get_report_chunks(session_id)

    async def get_analysis(self, session_id: str) -> str:
        """Get the stored analysis for a session."""
        return await self.session_manager.get_analysis(session_id)

    async def add_chat_message(
        self, session_id: str, role: str, content: str
    ) -> None:
        """Record a chat message in the session history."""
        await self.session_manager.add_chat_message(session_id, role, content)

    async def list_user_sessions(self, user_id: str) -> list[dict]:
        """
        List all sessions for a user.

        Args:
            user_id: User identifier.

        Returns:
            List of session summaries.
        """
        return await self.session_manager.list_sessions(user_id)
