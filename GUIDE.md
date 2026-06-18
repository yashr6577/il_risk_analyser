# Risk Report Analyzer — Setup & Execution Guide

This guide describes how to configure, run, and verify the Risk Report Analyzer system (FastAPI backend + Next.js frontend).

---

## System Architecture Overview

```mermaid
graph TD
    User([User / Underwriter]) <--> Frontend[Next.js App / http://localhost:3000]
    Frontend <--> |HTTP & SSE Streaming| Backend[FastAPI App / http://localhost:8080]
    Backend <--> |ADK Orchestration| Gemini[Google GenAI / Vertex AI]
    Backend <--> |Session Storage| Firestore[(Google Cloud Firestore)]
```

- **Frontend**: Next.js (TypeScript, Tailwind CSS) displaying a dual-pane layout: a document upload/analysis pane and a streaming chat conversation container.
- **Backend**: FastAPI (Python 3.11) handling file extraction (PDF/TXT), chunking, relevance retrieval (TF-IDF), and agent orchestration using the **Google Agent Development Kit (ADK)**.
- **AI Models**: Gemini 2.5 Pro for deep underwriting analysis, Gemini 2.5 Flash for low-latency grounded Q&A.
- **Database (Optional)**: Firebase/Firestore for persisting session states, analysis documents, and conversation history.

---

## Prerequisites

Ensure you have the following installed on your developer machine:
- **Node.js 18 or 20+** (with npm)
- **Python 3.11+**
- **pip** (Python package installer)
- A **Google Gemini API Key** or a **Google Cloud Platform Project** with Vertex AI enabled.

---

## 1. Backend Setup & Configuration

### A. Install Dependencies
Open a terminal in the root of the project, navigate to the `backend` directory, and install the required Python packages:
```bash
cd backend
pip install -r requirements.txt
```

### B. Configure Environment Variables
Copy `.env.example` to create your local `.env` file:
```bash
cp .env.example .env
```
Open `backend/.env` in your editor and configure the settings according to your environment.

#### Configuration Matrix:

| Category | Environment Variable | Value / Description |
|---|---|---|
| **API Authentication** | `GOOGLE_API_KEY` | Your Gemini Developer API Key (not needed if using Vertex AI client). |
| **Vertex AI genai Client** | `GOOGLE_GENAI_USE_VERTEXAI` | Set to `1` to run the GenAI SDK through Google Cloud Vertex AI instead of standard Developer API. |
| | `GOOGLE_CLOUD_PROJECT` | GCP Project ID (e.g. `il-gcp-prj-aiagentspace-ss`). |
| | `GOOGLE_CLOUD_LOCATION` | GCP location (e.g. `asia-south1` or `us-central1`). |
| **Session Memory Backend** | `USE_VERTEX_SESSIONS` | Set to `1` to persist ADK session memory via Vertex AI Agent Engine. |
| | `AGENT_ENGINE_ID` | The Agent Engine ID identifier (if `USE_VERTEX_SESSIONS=1`). |
| **Firestore Persistence** | `USE_FIREBASE_SESSIONS` | Set to `1` to enable Firebase Firestore session store instead of local memory. |
| | `FIREBASE_DATABASE_ID` | Custom Firestore database instance name (e.g., `il-gcp-aiagentspacedb-ss`). |
| | `FIRESTORE_SESSIONS_COLLECTION`| Firestore Collection Name (defaults to `risk_agent_sessions`). |
| | `FIREBASE_SERVICE_ACCOUNT_PATH`| Path to the JSON service account credentials file (local only). |
| | `FIREBASE_CLIENT_EMAIL` | Service Account client email (alternative to path variable). |
| | `FIREBASE_PRIVATE_KEY` | Service Account private key string (alternative to path variable). |

### C. Start the Backend Server
Launch the FastAPI application using Uvicorn:
```bash
python -m uvicorn app.main:app --port 8080 --reload
```
You can verify the backend is active by opening `http://localhost:8080/api/health` in your browser.

---

## 2. Frontend Setup & Configuration

### A. Install Node Dependencies
Open a separate terminal window, navigate to the `frontend` directory, and install the npm packages:
```bash
cd frontend
npm install
```

### B. Configure Environment Variables
Create the local frontend environment file:
```bash
cp .env.local.example .env.local
```
Open `frontend/.env.local` and specify the backend API address (default local address is already pre-configured):
```env
NEXT_PUBLIC_API_URL=http://localhost:8080
```

### C. Start the Frontend Dev Server
Run the Next.js development server:
```bash
npm run dev
```
The user interface will be accessible at [http://localhost:3000](http://localhost:3000).

---

## 3. End-to-End Verification Flow

1. Open **[http://localhost:3000](http://localhost:3000)** in your browser.
2. Drag and drop or upload a sample property risk report (PDF or TXT).
3. Wait for the extraction and analysis to complete. The structured property underwriting analysis will be rendered in markdown inside the left panel.
4. Use the chat pane on the right side to ask questions related to the report (e.g., *"What is the sprinkler coverage?"* or *"What are the construction hazards?"*).
5. Verify that out-of-context questions are gracefully blocked as per the grounding rules.
