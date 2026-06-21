"""
Risk Analysis Agent using Google Agent Development Kit (ADK).

This module serves dual purposes:
  1. Standalone ADK agent — run via `adk web app` or `adk run app/agents`
  2. FastAPI integration — used by the backend API via RiskAnalysisAgent wrapper

The `root_agent` at module level is the single Agent instance used in both modes.
ADK CLI discovers it via __init__.py; FastAPI uses it through the wrapper class.
"""

from __future__ import annotations

import logging
import os
import sys
from typing import AsyncGenerator

# Ensure the parent directory of 'app' is in sys.path so that absolute imports work when run via ADK CLI.
_current_dir = os.path.dirname(os.path.abspath(__file__))
_backend_dir = os.path.dirname(os.path.dirname(_current_dir))
if _backend_dir not in sys.path:
    sys.path.insert(0, _backend_dir)

from google import genai
from google.adk.agents import Agent
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

# Load environment variables from nearest .env file.
# - ADK CLI mode: ADK loads app/agents/.env first, then this picks up backend/.env
#   (with override=False, agent-level vars take precedence)
# - FastAPI mode: This loads backend/.env into os.environ
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

from app.agents.prompts import (
    ANALYSIS_SYSTEM_PROMPT,
    CHAT_SYSTEM_PROMPT,
    CHUNK_CONTEXT_TEMPLATE,
)
from app.agents.tools import analyze_risk_report, retrieve_relevant_chunks

logger = logging.getLogger(__name__)


# ── ADK Root Agent ───────────────────────────────────────────────────────────
# Single Agent instance shared between ADK CLI and FastAPI backend.
#
# ADK CLI: discovered via __init__.py → `from .agent import root_agent`
#   Users can paste a risk report and interact with the agent directly.
#
# FastAPI: RiskAnalysisAgent._get_analysis_agent() returns this same instance.

root_agent = Agent(
    name="risk_analysis_agent",
    model=os.environ.get("GEMINI_ANALYSIS_MODEL", "gemini-2.5-pro"),
    instruction=ANALYSIS_SYSTEM_PROMPT,
    tools=[analyze_risk_report],
)


# ── FastAPI Wrapper ──────────────────────────────────────────────────────────

class RiskAnalysisAgent:
    """
    ADK-based agent for insurance risk report analysis and Q&A.

    Wraps Google ADK Agent and Runner to provide:
    - Initial report analysis using Gemini 2.5 Pro (via root_agent)
    - Contextual chat follow-ups using Gemini 2.5 Flash
    - Streaming responses for real-time frontend rendering
    - Session-aware state management
    """

    def __init__(self) -> None:
        from app.config import get_settings

        self._settings = get_settings()
        self._client = None
        self._chat_agent = None

        # Configure Vertex AI Session Service or default to InMemory Session Service
        if self._settings.use_vertex_sessions:
            from google.adk.sessions import VertexAiSessionService
            self._session_service = VertexAiSessionService(
                project=self._settings.google_cloud_project,
                location=self._settings.google_cloud_location,
                agent_engine_id=self._settings.agent_engine_id,
            )
            logger.info(
                "Vertex AI Session Service activated: project=%s, location=%s, agent_engine_id=%s",
                self._settings.google_cloud_project,
                self._settings.google_cloud_location,
                self._settings.agent_engine_id,
            )
        else:
            self._session_service = InMemorySessionService()
            logger.info("In-memory session service activated")

        self._initialize_client()

    def _initialize_client(self) -> None:
        """Initialize the Google GenAI client."""
        kwargs = {}
        if self._settings.google_genai_use_vertexai:
            kwargs["vertexai"] = True
            if self._settings.google_cloud_project:
                kwargs["project"] = self._settings.google_cloud_project
            if self._settings.google_cloud_location:
                kwargs["location"] = self._settings.google_cloud_location
            logger.info(
                "GenAI client initialized with Vertex AI backend: project=%s, location=%s",
                kwargs.get("project"), kwargs.get("location")
            )
        elif self._settings.google_api_key:
            kwargs["api_key"] = self._settings.google_api_key
            logger.info("GenAI client initialized with API key")
        else:
            logger.info("GenAI client initialized with default credentials")

        self._client = genai.Client(**kwargs)

    def _get_analysis_agent(self) -> Agent:
        """Get the analysis agent (Gemini 2.5 Pro).

        Returns the module-level root_agent — the same Agent instance
        used by both ADK CLI and this FastAPI wrapper.
        """
        return root_agent

    def _get_chat_agent(self) -> Agent:
        """Get or create the chat agent (Gemini 2.5 Flash)."""
        if self._chat_agent is None:
            self._chat_agent = Agent(
                name="risk_chat_agent",
                model=self._settings.gemini_chat_model,
                instruction=CHAT_SYSTEM_PROMPT,
            )
            logger.info(
                "Chat agent created with model: %s",
                self._settings.gemini_chat_model,
            )
        return self._chat_agent

    async def analyze_report(self, report_text: str, session_id: str) -> str:
        """
        Generate a structured risk analysis for an uploaded report.

        Uses the analysis agent (Gemini 2.5 Pro) with the analyze_risk_report
        tool to produce a comprehensive underwriting risk assessment.

        Args:
            report_text: Full extracted text from the uploaded report.
            session_id: Unique session identifier for state management.

        Returns:
            Generated analysis as Markdown text.
        """
        logger.info(
            "Starting report analysis: session=%s, text_length=%d",
            session_id, len(report_text),
        )

        agent = self._get_analysis_agent()

        runner = Runner(
            agent=agent,
            app_name="risk_analyzer",
            session_service=self._session_service,
        )

        # Create ADK session
        session = await self._session_service.create_session(
            app_name="risk_analyzer",
            user_id=session_id,
        )

        # Build the analysis prompt with the report text
        analysis_prompt = (
            f"Please analyze the following risk report and generate a comprehensive "
            f"underwriting risk assessment. Use the analyze_risk_report tool with "
            f"the report text, then produce your structured analysis.\n\n"
            f"--- RISK REPORT START ---\n{report_text}\n--- RISK REPORT END ---"
        )

        # Create the user message content
        user_content = types.Content(
            role="user",
            parts=[types.Part.from_text(text=analysis_prompt)],
        )

        # Run the agent and collect the full response
        full_response = ""
        async for event in runner.run_async(
            user_id=session_id,
            session_id=session.id,
            new_message=user_content,
        ):
            if event.is_final_response():
                if event.content and event.content.parts:
                    for part in event.content.parts:
                        if part.text:
                            full_response += part.text

        if not full_response.strip():
            logger.warning("Analysis agent returned empty response for session %s", session_id)
            full_response = "Analysis could not be generated. Please try uploading the report again."

        logger.info(
            "Report analysis completed: session=%s, response_length=%d",
            session_id, len(full_response),
        )
        return full_response

    async def chat_stream(
        self,
        message: str,
        session_id: str,
        report_chunks: list[str],
        analysis: str,
    ) -> AsyncGenerator[str, None]:
        """
        Stream a contextual chat response based on the report.

        Uses the chat agent (Gemini 2.5 Flash) with relevant chunks
        injected as context for grounded responses.

        Args:
            message: User's question or message.
            session_id: Session identifier.
            report_chunks: All text chunks from the report.
            analysis: Previously generated analysis.

        Yields:
            Response text chunks as they are generated.
        """
        logger.info(
            "Chat stream started: session=%s, message_length=%d, chunks=%d",
            session_id, len(message), len(report_chunks),
        )

        # Retrieve relevant chunks using TF-IDF scoring
        relevant_chunks = retrieve_relevant_chunks(
            query=message,
            chunks=report_chunks,
            top_k=self._settings.top_k_chunks,
        )

        # Build context from relevant chunks
        context_parts = []
        for idx, chunk in enumerate(relevant_chunks, start=1):
            context_parts.append(
                CHUNK_CONTEXT_TEMPLATE.format(chunk_index=idx, chunk_text=chunk)
            )
        context = "\n".join(context_parts)

        # Format the chat system prompt with context and analysis
        formatted_instruction = CHAT_SYSTEM_PROMPT.format(
            context=context,
            analysis=analysis,
        )

        # Create a dedicated chat agent instance with the formatted context
        chat_agent = Agent(
            name="risk_chat_agent",
            model=self._settings.gemini_chat_model,
            instruction=formatted_instruction,
        )

        runner = Runner(
            agent=chat_agent,
            app_name="risk_chat",
            session_service=self._session_service,
        )

        # Create or reuse session
        session = await self._session_service.create_session(
            app_name="risk_chat",
            user_id=session_id,
        )

        # Build user message
        user_content = types.Content(
            role="user",
            parts=[types.Part.from_text(text=message)],
        )

        # Stream response
        async for event in runner.run_async(
            user_id=session_id,
            session_id=session.id,
            new_message=user_content,
        ):
            if event.is_final_response():
                if event.content and event.content.parts:
                    for part in event.content.parts:
                        if part.text:
                            yield part.text

        logger.info("Chat stream completed for session %s", session_id)

    async def chat_non_streaming(
        self,
        message: str,
        session_id: str,
        report_chunks: list[str],
        analysis: str,
    ) -> str:
        """
        Generate a non-streaming chat response (fallback).

        Args:
            message: User's question.
            session_id: Session identifier.
            report_chunks: Report text chunks.
            analysis: Generated analysis.

        Returns:
            Complete response text.
        """
        full_response = ""
        async for chunk in self.chat_stream(
            message=message,
            session_id=session_id,
            report_chunks=report_chunks,
            analysis=analysis,
        ):
            full_response += chunk

        return full_response


# ── Module-level singleton ───────────────────────────────────────────────────

_agent_instance: RiskAnalysisAgent | None = None


def get_risk_agent() -> RiskAnalysisAgent:
    """Get or create the RiskAnalysisAgent singleton."""
    global _agent_instance
    if _agent_instance is None:
        _agent_instance = RiskAnalysisAgent()
    return _agent_instance
