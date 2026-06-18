"""
FastAPI API endpoints for the Risk Report Analyzer.

Provides:
- POST /api/analyze — Upload and analyze a risk report
- POST /api/chat/stream — Stream contextual chat responses
- GET /api/health — Health check endpoint
"""

from __future__ import annotations

import html
import logging
import re
from typing import AsyncGenerator

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import StreamingResponse

from app.agents.risk_agent import get_risk_agent
from app.api.schemas import AnalysisResponse, ChatRequest, HealthResponse
from app.config import get_settings
from app.services.analysis_service import AnalysisService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["Risk Analysis"])

# ── Service instances ────────────────────────────────────────────────────────
_analysis_service: AnalysisService | None = None


def get_analysis_service() -> AnalysisService:
    """Get or create the AnalysisService singleton."""
    global _analysis_service
    if _analysis_service is None:
        _analysis_service = AnalysisService()
    return _analysis_service


# ── Input Sanitization ───────────────────────────────────────────────────────

def sanitize_input(text: str) -> str:
    """
    Sanitize user input to prevent injection attacks.

    Args:
        text: Raw user input.

    Returns:
        Sanitized text.
    """
    # Remove null bytes
    text = text.replace("\x00", "")
    # Escape HTML entities
    text = html.escape(text, quote=True)
    # Remove control characters (keep newlines and tabs)
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", text)
    return text.strip()


# ── POST /api/analyze ────────────────────────────────────────────────────────

@router.post(
    "/analyze",
    response_model=AnalysisResponse,
    summary="Upload and analyze a risk report",
    description="Upload a PDF or TXT risk report for automated underwriting analysis.",
)
async def analyze_report(
    file: UploadFile = File(..., description="PDF or TXT risk report file"),
    user_id: str = Form(
        default="anonymous",
        description="User identifier",
    ),
) -> AnalysisResponse:
    """
    Upload a risk report and generate a structured underwriting analysis.

    This endpoint:
    1. Validates the uploaded file (type, size)
    2. Extracts text from the document
    3. Chunks the text for contextual retrieval
    4. Generates a comprehensive risk analysis via Gemini 2.5 Pro
    5. Creates a stateful session for follow-up Q&A
    6. Returns the session ID and analysis
    """
    logger.info(
        "Analyze request: filename=%s, content_type=%s, user_id=%s",
        file.filename, file.content_type, user_id,
    )

    # Sanitize user_id
    user_id = sanitize_input(user_id) or "anonymous"

    # Validate filename
    if not file.filename:
        raise HTTPException(status_code=400, detail="No filename provided")

    try:
        # Read file content
        file_content = await file.read()

        if len(file_content) == 0:
            raise HTTPException(status_code=400, detail="Uploaded file is empty")

        # Process through analysis pipeline
        service = get_analysis_service()
        result = await service.process_report(
            file_content=file_content,
            filename=file.filename,
            content_type=file.content_type,
            user_id=user_id,
        )

        logger.info(
            "Analysis completed: session=%s, filename=%s",
            result["session_id"], file.filename,
        )

        return AnalysisResponse(
            session_id=result["session_id"],
            analysis=result["analysis"],
            filename=result.get("filename", ""),
            created_at=result.get("created_at", ""),
        )

    except ValueError as e:
        logger.warning("Analysis validation error: %s", str(e))
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error("Analysis failed: %s", str(e), exc_info=True)
        raise HTTPException(
            status_code=500,
            detail="An error occurred while processing the report. Please try again.",
        )


# ── POST /api/chat/stream ───────────────────────────────────────────────────

@router.post(
    "/chat/stream",
    summary="Stream a contextual chat response",
    description="Send a question about the analyzed report and receive a streaming response.",
)
async def chat_stream(request: ChatRequest):
    """
    Stream a contextual chat response based on the uploaded report.

    This endpoint:
    1. Loads the session data (report chunks, analysis)
    2. Retrieves relevant chunks via TF-IDF scoring
    3. Streams the response from Gemini 2.5 Flash
    4. Records the conversation in session history
    """
    logger.info(
        "Chat request: session=%s, message_length=%d",
        request.session_id, len(request.message),
    )

    # Sanitize input
    message = sanitize_input(request.message)
    if not message:
        raise HTTPException(status_code=400, detail="Message cannot be empty")

    # Load session
    service = get_analysis_service()
    session_data = await service.get_session_data(request.session_id)

    if session_data is None:
        raise HTTPException(
            status_code=404,
            detail="Session not found. Please upload a report first.",
        )

    report_chunks = session_data.get("report_chunks", [])
    analysis = session_data.get("analysis", "")

    if not report_chunks and not analysis:
        raise HTTPException(
            status_code=400,
            detail="No report data found in session. Please re-upload the report.",
        )

    # Record user message
    await service.add_chat_message(request.session_id, "user", message)

    # Stream response
    async def generate_stream() -> AsyncGenerator[str, None]:
        """Generate streaming response chunks."""
        agent = get_risk_agent()
        full_response = ""

        try:
            async for chunk in agent.chat_stream(
                message=message,
                session_id=request.session_id,
                report_chunks=report_chunks,
                analysis=analysis,
            ):
                full_response += chunk
                yield chunk

            # Record assistant response after streaming completes
            if full_response:
                await service.add_chat_message(
                    request.session_id, "assistant", full_response
                )
        except Exception as e:
            logger.error(
                "Chat streaming error for session %s: %s",
                request.session_id, str(e), exc_info=True,
            )
            error_msg = "An error occurred while generating the response."
            yield error_msg
            await service.add_chat_message(
                request.session_id, "assistant", error_msg
            )

    return StreamingResponse(
        generate_stream(),
        media_type="text/plain",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "Transfer-Encoding": "chunked",
            "X-Session-Id": request.session_id,
        },
    )


# ── GET /api/health ──────────────────────────────────────────────────────────

@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Health check",
    description="Check if the API service is running and healthy.",
)
async def health_check() -> HealthResponse:
    """Return service health status."""
    settings = get_settings()
    return HealthResponse(
        status="healthy",
        environment=settings.env.value,
        version="1.0.0",
    )
