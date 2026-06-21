# Risk Report Analyzer — Backend Context

> **Complete technical documentation for the Python/FastAPI/Google ADK backend.**
> Last updated: 2026-06-18

---

## Table of Contents

1. [Overview](#overview)
2. [Architecture](#architecture)
3. [Tech Stack](#tech-stack)
4. [Project Structure](#project-structure)
5. [Configuration](#configuration)
6. [API Endpoints](#api-endpoints)
7. [Google ADK Agent](#google-adk-agent)
8. [System Prompts](#system-prompts)
9. [Custom ADK Tool](#custom-adk-tool)
10. [Retrieval Strategy](#retrieval-strategy)
11. [Report Parsing](#report-parsing)
12. [Session Management](#session-management)
13. [Analysis Pipeline](#analysis-pipeline)
14. [Structured Logging](#structured-logging)
15. [Security](#security)
16. [Docker & Deployment](#docker--deployment)
17. [Dependencies](#dependencies)
18. [Environment Variables](#environment-variables)
19. [Getting Started](#getting-started)

---

## Overview

The backend is a **FastAPI** application that serves as the AI orchestration layer for the Risk Report Analyzer. It ingests PDF/TXT risk reports, generates structured underwriting risk assessments using **Google Agent Development Kit (ADK)** and **Gemini** models, and provides a contextual conversational interface for follow-up questions grounded strictly in the uploaded report.

**No LangChain, LlamaIndex, CrewAI, or vector databases are used.** The project relies entirely on Google ADK + Gemini with a manual TF-IDF retrieval mechanism.

---

## Architecture

```
User Request
    ↓
FastAPI (app/main.py)
    ↓
API Router (app/api/endpoints.py)
    ↓
AnalysisService (app/services/analysis_service.py)
    ↓
┌──────────────────────────────────┐
│  Google ADK Runner               │
│  ├── RiskAnalysisAgent           │
│  │   ├── Gemini 2.5 Pro (analysis)│
│  │   └── Gemini 2.5 Flash (chat) │
│  ├── analyze_risk_report tool    │
│  └── TF-IDF chunk retrieval      │
└──────────────────────────────────┘
    ↓
SessionManager (app/sessions/session_manager.py)
    ↓
┌──────────────────────┐
│ LocalSessionStore    │ ← ENV=local (in-memory dict)
│ FirestoreSessionStore│ ← ENV=prod  (Google Cloud Firestore)
└──────────────────────┘
```

---

## Tech Stack

| Component | Technology | Version |
|---|---|---|
| Framework | FastAPI | 0.115.12 |
| ASGI Server | Uvicorn | 0.34.3 |
| AI Orchestration | Google ADK | ≥1.3.0 |
| AI SDK | Google GenAI | ≥1.14.0 |
| Analysis Model | Gemini 2.5 Pro | — |
| Chat Model | Gemini 2.5 Flash | — |
| Database (prod) | Google Cloud Firestore | ≥2.20.1 |
| Configuration | Pydantic Settings | ≥2.8.1 |
| PDF Processing | PyPDF2 | ≥3.0.1 |
| Logging | python-json-logger | ≥3.3.0 |
| Python | — | 3.11+ |

---

## Project Structure

```
backend/
├── app/
│   ├── __init__.py                 # Package marker
│   ├── config.py                   # Pydantic Settings configuration
│   ├── main.py                     # FastAPI app factory, CORS, logging, lifespan
│   │
│   ├── api/
│   │   ├── __init__.py
│   │   ├── endpoints.py           # POST /api/analyze, POST /api/chat/stream, GET /api/health
│   │   └── schemas.py             # Pydantic request/response models
│   │
│   ├── agents/
│   │   ├── __init__.py
│   │   ├── prompts.py             # ANALYSIS_SYSTEM_PROMPT, CHAT_SYSTEM_PROMPT, CHUNK_CONTEXT_TEMPLATE
│   │   ├── tools.py               # analyze_risk_report tool + TF-IDF retrieve_relevant_chunks
│   │   └── agent.py               # Dual-purpose: Standalone ADK agent + FastAPI wrapper
│   │
│   ├── services/
│   │   ├── __init__.py
│   │   ├── report_parser.py       # PDF/TXT extraction, text cleaning, sentence-boundary chunking
│   │   ├── analysis_service.py    # Pipeline orchestrator (validate → extract → chunk → analyze → persist)
│   │   └── firestore_service.py   # Direct Firestore CRUD operations
│   │
│   └── sessions/
│       ├── __init__.py
│       ├── local_session.py       # In-memory session store (development)
│       ├── firestore_session.py   # Firestore-backed session store (production)
│       └── session_manager.py     # Factory that auto-selects backend based on ENV
│
├── requirements.txt               # Pinned Python dependencies
├── Dockerfile                     # Multi-stage build for Cloud Run
└── .env.example                   # Environment variable template
```

---

## Configuration

**File:** `app/config.py`

Uses **Pydantic Settings** with automatic `.env` file loading. The `Settings` class is cached as a singleton via `@lru_cache()`.

### Key Settings

| Variable | Default | Description |
|---|---|---|
| `ENV` | `local` | Environment mode (`local` or `prod`) |
| `PROJECT_ID` | `None` | Google Cloud project ID (required for prod) |
| `GOOGLE_API_KEY` | `None` | Gemini API key (local development) |
| `FIRESTORE_COLLECTION` | `risk_sessions` | Firestore collection name |
| `GEMINI_ANALYSIS_MODEL` | `gemini-2.5-pro` | Model for initial deep analysis |
| `GEMINI_CHAT_MODEL` | `gemini-2.5-flash` | Model for conversational follow-ups |
| `MAX_FILE_SIZE_MB` | `50` | Maximum upload file size |
| `CHUNK_SIZE` | `1000` | Characters per text chunk |
| `CHUNK_OVERLAP` | `200` | Overlap between consecutive chunks |
| `TOP_K_CHUNKS` | `5` | Number of chunks retrieved per query |
| `ALLOWED_ORIGINS` | `http://localhost:3000,...` | CORS allowed origins |

### Derived Properties

- `is_production` — `True` when `ENV=prod`
- `max_file_size_bytes` — `MAX_FILE_SIZE_MB * 1024 * 1024`
- `allowed_file_types_list` — Splits comma-separated MIME types
- `allowed_origins_list` — Splits comma-separated origins

---

## API Endpoints

### `POST /api/analyze`

Upload and analyze a risk report.

**Input:** `multipart/form-data`
- `file` (required) — PDF or TXT file
- `user_id` (optional, default: `"anonymous"`) — User identifier

**Flow:**
1. Validate file (type, size, extension)
2. Extract text (PyPDF2 for PDF, encoding-aware for TXT)
3. Chunk text (overlapping sliding window with sentence boundary detection)
4. Generate analysis via ADK agent (Gemini 2.5 Pro)
5. Create session with report text, chunks, and analysis
6. Return response

**Response:**
```json
{
  "session_id": "uuid",
  "analysis": "# Markdown analysis...",
  "filename": "report.pdf",
  "created_at": "2026-06-18T12:00:00"
}
```

### `POST /api/chat/stream`

Stream a contextual chat response.

**Input:** `application/json`
```json
{
  "session_id": "uuid",
  "message": "What are the highest severity risks?"
}
```

**Flow:**
1. Load session (validate it exists)
2. Retrieve relevant chunks via TF-IDF scoring
3. Inject chunks into chat system prompt
4. Stream response via ADK Runner (Gemini 2.5 Flash)
5. Record conversation in session history

**Response:** `StreamingResponse` with `text/plain`, chunked transfer encoding.

### `GET /api/health`

**Response:**
```json
{
  "status": "healthy",
  "environment": "local",
  "version": "1.0.0"
}
```

### `GET /api/sessions`

Retrieve summaries of all previous analysis sessions for a user.

**Query Parameter:**
- `user_id` (optional, default: `"anonymous"`) — User identifier

**Response:**
```json
[
  {
    "session_id": "uuid",
    "user_id": "anonymous",
    "filename": "report.pdf",
    "created_at": "2026-06-18T12:00:00",
    "updated_at": "2026-06-18T12:00:00"
  }
]
```

### `GET /api/sessions/{session_id}`

Retrieve the full details of a specific session (including analysis and conversation logs).

**Response:**
```json
{
  "session_id": "uuid",
  "user_id": "anonymous",
  "analysis": "# Markdown analysis...",
  "filename": "report.pdf",
  "chat_history": [
    {
      "role": "user",
      "content": "What is the premium adjustment?",
      "timestamp": "2026-06-18T12:05:00"
    }
  ],
  "created_at": "2026-06-18T12:00:00",
  "updated_at": "2026-06-18T12:05:00"
}
```

### `DELETE /api/sessions/{session_id}`

Delete a previous risk analysis session from database storage.

**Response:**
```json
{
  "status": "success",
  "message": "Session deleted."
}
```

### Input Sanitization

All user inputs go through `sanitize_input()`:
- Removes null bytes
- Escapes HTML entities
- Strips control characters (preserves newlines/tabs)

---

## Google ADK Agent

**File:** `app/agents/agent.py`

### `RiskAnalysisAgent` Class

A singleton class (`get_risk_agent()`) that wraps Google ADK components.

**Initialization:**
- Creates `genai.Client` (API key for local, default credentials for prod)
- Creates `InMemorySessionService` for ADK session tracking
- Lazily creates two ADK `Agent` instances

**Dual Model Strategy:**

| Agent | Model | Purpose |
|---|---|---|
| `risk_analysis_agent` | Gemini 2.5 Pro | Deep initial analysis (higher quality) |
| `risk_chat_agent` | Gemini 2.5 Flash | Conversational follow-ups (lower latency) |

### `analyze_report(report_text, session_id) → str`

1. Creates ADK `Agent` with `ANALYSIS_SYSTEM_PROMPT` and `analyze_risk_report` tool
2. Creates ADK `Runner` with `InMemorySessionService`
3. Creates ADK session
4. Sends report text as user message
5. Iterates `runner.run_async()` events, collecting final response parts
6. Returns complete Markdown analysis

### `chat_stream(message, session_id, report_chunks, analysis) → AsyncGenerator[str]`

1. Retrieves top-K relevant chunks via `retrieve_relevant_chunks()` (TF-IDF)
2. Formats `CHAT_SYSTEM_PROMPT` with injected context and analysis
3. Creates a new ADK `Agent` with the formatted instruction
4. Creates ADK `Runner` and session
5. Yields response text parts as they arrive from `runner.run_async()`

---

## System Prompts

**File:** `app/agents/prompts.py`

### `ANALYSIS_SYSTEM_PROMPT`

Used with Gemini 2.5 Pro. Instructs the model to generate a structured assessment with these required sections:

1. **Executive Summary** — 3-5 sentence overview
2. **Identified Risks** — Each risk with source, description, and impact
3. **Risk Severity Classification** — 🔴 High / 🟡 Medium / 🟢 Low
4. **Financial Exposure** — Maximum probable loss, expected loss range, coverage gaps
5. **Mitigation Recommendations** — Immediate, short-term (30-90 days), long-term
6. **Underwriter Notes** — Premium adjustments, special conditions, follow-up recommendations

**Critical rules:** Use ONLY report data, never fabricate, reference specific sections.

### `CHAT_SYSTEM_PROMPT`

Used with Gemini 2.5 Flash. Contains strict context grounding rules:

- **Rejected topics:** General insurance questions, regulatory questions, market data, weather history, external knowledge, historical claims not in report, industry benchmarks
- **Rejection phrase:** `"I'm sorry, but that information is outside the context of the provided risk report."`
- **Placeholders:** `{context}` (injected chunks) and `{analysis}` (previous analysis)

### `CHUNK_CONTEXT_TEMPLATE`

Wraps each retrieved chunk with numbered delimiters for the chat prompt.

---

## Custom ADK Tool

**File:** `app/agents/tools.py`

### `analyze_risk_report(report_text: str) → dict`

A Python function registered as an ADK tool. The analysis agent invokes this during report processing.

**Returns:**
```python
{
    "report_text": "...",           # Full report text
    "sections_found": [...],        # Detected section headings
    "risk_indicators": [...],       # Risk keywords with occurrence counts
    "text_statistics": {...},       # Word count, sentence count, etc.
    "instruction": "..."            # Analysis instruction for the agent
}
```

**Internal helpers:**
- `_extract_sections()` — Detects Markdown headings, ALL CAPS lines, numbered sections
- `_identify_risk_indicators()` — Counts occurrences of 40+ insurance risk keywords
- `_calculate_text_stats()` — Characters, words, sentences, paragraphs, avg words/sentence

---

## Retrieval Strategy

**File:** `app/agents/tools.py` → `retrieve_relevant_chunks()`

**No vector databases used.** Implements lightweight TF-IDF scoring:

1. **Tokenization** — Regex `\b[a-z]{2,}\b`, removes 70+ English stopwords
2. **IDF Calculation** — Smoothed IDF: `log((N+1)/(df+1)) + 1` across all chunks
3. **TF-IDF Scoring** — Normalized TF (`tf/max_tf`) × IDF per query token per chunk
4. **Boosting:**
   - **Exact phrase match:** 2× score multiplier
   - **Multi-term co-occurrence:** `1 + 0.3 * matched_terms` multiplier
5. **Fallback** — If no chunks score > 0, returns the first `top_k` chunks

**Configuration:** `CHUNK_SIZE=1000`, `CHUNK_OVERLAP=200`, `TOP_K_CHUNKS=5`

---

## Report Parsing

**File:** `app/services/report_parser.py`

### `ReportParser` Class

**Validation:**
- File extension check (`.pdf`, `.txt`)
- MIME type check (lenient — warns but doesn't block on mismatch)
- File size check (configurable, default 50MB)

**PDF Extraction (`_extract_pdf`):**
- Uses `PyPDF2.PdfReader`
- Preserves page ordering with `[Page N]` markers
- Raises `ValueError` for image-only PDFs

**TXT Extraction (`_extract_txt`):**
- Tries encodings in order: `utf-8` → `utf-8-sig` → `latin-1` → `cp1252`
- Falls back to `utf-8` with error replacement

**Text Cleaning (`_clean_text`):**
- Unicode normalization (NFKC)
- Collapse multiple whitespace (preserves newlines)
- Remove control characters
- Strip null bytes

**Chunking (`chunk_text`):**
- Sliding window: `start += chunk_size - overlap`
- Sentence boundary detection: scans ±100 chars around break point for `.!?\s`
- Returns list of cleaned chunks

---

## Session Management

### Factory Pattern

**File:** `app/sessions/session_manager.py`

`get_session_store()` auto-detects the environment:
- `ENV=local` (and `use_vertex_sessions=false`) → `LocalSessionStore` (in-memory Python dict)
- `ENV=prod` OR `use_vertex_sessions=true` OR `use_firebase_sessions=true` → `FirestoreSessionStore` (Google Cloud Firestore)

### Session Data Schema

```python
{
    "session_id": "uuid",
    "user_id": "string",
    "report_text": "full extracted text",
    "report_chunks": ["chunk1", "chunk2", ...],
    "analysis": "markdown analysis",
    "filename": "report.pdf",
    "chat_history": [
        {"role": "user", "content": "...", "timestamp": "ISO8601"},
        {"role": "assistant", "content": "...", "timestamp": "ISO8601"}
    ],
    "created_at": "ISO8601",
    "updated_at": "ISO8601"
}
```

### `LocalSessionStore` (`app/sessions/local_session.py`)
- In-memory `dict[str, dict]`
- Full CRUD: `create_session`, `get_session`, `update_session`, `delete_session`
- `add_chat_message` — appends to `chat_history` list
- `list_sessions` — returns summaries without large fields

### `FirestoreSessionStore` (`app/sessions/firestore_session.py`)
- Lazy `firestore.AsyncClient` initialization
- Uses `ArrayUnion` for atomic chat history append (when `use_vertex_sessions` is disabled)
- **Combined Session Handling**: If `use_vertex_sessions` is enabled, `add_chat_message` bypasses writing `chat_history` to Firestore (saving database write operations) because the dynamic conversation turns are persisted in the cloud by Vertex AI Session Service. Static data (report text, chunks, and analysis) is written once to Firestore on initial upload to build the contextual system prompts.
- Documents stored in configurable collection (default: `risk_sessions`)
- Ordered listing with user-scoped queries

### `SessionManager` (`app/sessions/session_manager.py`)
- Unified interface delegating to the active backend
- Additional methods: `get_report_chunks`, `get_analysis`, `validate_session_owner`

---

## Analysis Pipeline

**File:** `app/services/analysis_service.py`

### `AnalysisService.process_report()` Flow

```
1. Validate file (type, size, extension)
         ↓
2. Extract text (PyPDF2 / encoding-aware TXT)
         ↓
3. Chunk text (sliding window with sentence boundaries)
         ↓
4. Generate analysis via ADK agent (Gemini 2.5 Pro)
         ↓
5. Create session (store text, chunks, analysis, metadata)
         ↓
6. Return { session_id, analysis, filename, created_at }
```

---

## Structured Logging

**File:** `app/main.py` → `setup_logging()`

| Mode | Format | Target |
|---|---|---|
| Local | `timestamp | LEVEL | logger | message` | stdout |
| Production | JSON (`timestamp`, `severity`, `logger`, `message`) | Google Cloud Logging |

Uses `python-json-logger` for JSON formatting. Falls back to inline JSON if not installed.

**Suppressed loggers:** `httpcore`, `httpx`, `google`, `urllib3` (set to WARNING).

**Logged events:** uploads, session creation, analysis generation, chat requests, chunk retrieval scores, errors.

---

## Security

- **File validation:** Size limit (50MB), extension check, MIME type check
- **Input sanitization:** HTML entity escaping, control character removal, null byte stripping
- **No API key exposure:** Keys loaded from env vars, never in responses
- **CORS:** Configurable allowed origins, restricted methods
- **Non-root Docker user:** `appuser` in production image
- **Swagger docs disabled in production:** `docs_url=None` when `ENV=prod`

---

## Docker & Deployment

**File:** `Dockerfile`

**Multi-stage build:**
1. **Builder stage** — `python:3.11-slim`, installs gcc, pip installs to `/install`
2. **Production stage** — `python:3.11-slim`, copies installed packages, creates non-root user

**Key settings:**
- Exposes port `8080` (Cloud Run default)
- Health check: `python -c "import urllib.request; ..."` every 30s
- Single uvicorn worker (Cloud Run scales via instances)

**Cloud Run deployment:**
```bash
gcloud run deploy risk-analyzer-backend \
  --source . \
  --port 8080 \
  --set-env-vars ENV=prod,PROJECT_ID=my-project
```

---

## Dependencies

```
fastapi==0.115.12
uvicorn[standard]==0.34.3
google-adk>=1.3.0
google-genai>=1.14.0
google-cloud-firestore>=2.20.1
google-cloud-secret-manager>=2.22.0
pydantic-settings>=2.8.1
pydantic>=2.11.3
python-multipart>=0.0.20
PyPDF2>=3.0.1
markdown>=3.8.2
python-json-logger>=3.3.0
```

---

## Environment Variables

```env
ENV=local                              # "local" or "prod"
DEBUG=false
PROJECT_ID=                            # Google Cloud project (required for prod)
GOOGLE_API_KEY=                        # Gemini API key (required for local)
FIRESTORE_COLLECTION=risk_sessions
GEMINI_ANALYSIS_MODEL=gemini-2.5-pro
GEMINI_CHAT_MODEL=gemini-2.5-flash
HOST=0.0.0.0
PORT=8080
ALLOWED_ORIGINS=http://localhost:3000,http://localhost:8080
MAX_FILE_SIZE_MB=50
ALLOWED_FILE_TYPES=application/pdf,text/plain
CHUNK_SIZE=1000
CHUNK_OVERLAP=200
TOP_K_CHUNKS=5
```

---

## Getting Started

```bash
cd backend

# 1. Create environment file
cp .env.example .env
# Edit .env — add your GOOGLE_API_KEY

# 2. Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
# or: venv\Scripts\activate  # Windows

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the server
uvicorn app.main:app --reload --port 8080

# 5. Verify
# Open http://localhost:8080/docs for Swagger UI
# Or: curl http://localhost:8080/api/health
```
