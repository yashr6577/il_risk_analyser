"""
Pydantic schemas for API request/response validation.
"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


# ── Analysis ─────────────────────────────────────────────────────────────────

class AnalysisResponse(BaseModel):
    """Response returned after report analysis."""
    session_id: str = Field(..., description="Unique session identifier")
    analysis: str = Field(..., description="Generated risk analysis in Markdown")
    filename: str = Field("", description="Original filename of the uploaded report")
    created_at: str = Field(
        default_factory=lambda: datetime.utcnow().isoformat(),
        description="Timestamp of analysis creation",
    )


# ── Chat ─────────────────────────────────────────────────────────────────────

class ChatRequest(BaseModel):
    """Request body for chat endpoint."""
    session_id: str = Field(..., description="Session ID from analysis")
    message: str = Field(..., min_length=1, max_length=5000, description="User message")


class ChatResponse(BaseModel):
    """Non-streaming chat response (used for error cases)."""
    session_id: str
    response: str
    error: Optional[str] = None


# ── Health ───────────────────────────────────────────────────────────────────

class HealthResponse(BaseModel):
    """Health check response."""
    status: str = "healthy"
    environment: str = "local"
    version: str = "1.0.0"


# ── Session History ──────────────────────────────────────────────────────────

class SessionSummaryResponse(BaseModel):
    """Summary of a user session for listing."""
    session_id: str = Field(..., description="Unique session identifier")
    user_id: str = Field(..., description="Owner user identifier")
    filename: str = Field("", description="Name of the uploaded file")
    created_at: str = Field(..., description="Timestamp of session creation")
    updated_at: str = Field(..., description="Timestamp of last update")


class ChatMessageSchema(BaseModel):
    """Schema representing an individual chat message in history."""
    role: str = Field(..., description="Role of the message sender")
    content: str = Field(..., description="Content of the message")
    timestamp: str = Field(..., description="Timestamp of the message")


class SessionDetailResponse(BaseModel):
    """Detailed view of a session including static analysis and history."""
    session_id: str = Field(..., description="Unique session identifier")
    user_id: str = Field(..., description="Owner user identifier")
    analysis: str = Field(..., description="Markdown generated analysis")
    filename: str = Field("", description="Name of the uploaded file")
    chat_history: list[ChatMessageSchema] = Field(default_factory=list, description="Chat message history list")
    created_at: str = Field(..., description="Timestamp of session creation")
    updated_at: str = Field(..., description="Timestamp of last update")


# ── Internal Models ──────────────────────────────────────────────────────────

class SessionData(BaseModel):
    """Internal model for session state."""
    session_id: str
    user_id: str
    report_text: str = ""
    report_chunks: list[str] = Field(default_factory=list)
    analysis: str = ""
    filename: str = ""
    created_at: str = Field(
        default_factory=lambda: datetime.utcnow().isoformat(),
    )


class RiskAnalysisResult(BaseModel):
    """Structured result from risk analysis tool."""
    executive_summary: str = ""
    identified_risks: list[str] = Field(default_factory=list)
    risk_severity: dict[str, list[str]] = Field(default_factory=dict)
    financial_exposure: str = ""
    recommendations: list[str] = Field(default_factory=list)
    underwriter_notes: str = ""
    full_analysis: str = ""
