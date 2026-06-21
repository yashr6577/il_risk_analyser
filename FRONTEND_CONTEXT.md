# Risk Report Analyzer — Frontend Context

> **Complete technical documentation for the Next.js/React/TypeScript/Tailwind frontend.**
> Last updated: 2026-06-18

---

## Table of Contents

1. [Overview](#overview)
2. [Architecture](#architecture)
3. [Tech Stack](#tech-stack)
4. [Project Structure](#project-structure)
5. [Application Flow](#application-flow)
6. [Pages & Layout](#pages--layout)
7. [Components](#components)
8. [API Client](#api-client)
9. [Styling & Design System](#styling--design-system)
10. [Streaming Implementation](#streaming-implementation)
11. [SEO & Metadata](#seo--metadata)
12. [Responsive Design](#responsive-design)
13. [Docker & Deployment](#docker--deployment)
14. [Configuration](#configuration)
15. [Getting Started](#getting-started)

---

## Overview

The frontend is a **Next.js 16** application using the **App Router**, **React 19**, **TypeScript**, and **Tailwind CSS v4**. It provides a premium enterprise-grade dark-themed dashboard for uploading risk reports, viewing AI-generated analyses, and conducting contextual Q&A conversations with streaming responses.

---

## Architecture

```
Browser
  ↓
Next.js App Router
  ↓
┌──────────────────────────────────────────────────┐
│  page.tsx (Client Component — state management)  │
│  ├── FileUpload.tsx     → POST /api/analyze      │
│  ├── AnalysisView.tsx   ← Markdown rendering     │
│  └── ChatInterface.tsx  → POST /api/chat/stream   │
│                            (ReadableStream)       │
└──────────────────────────────────────────────────┘
  ↓
api.ts (API Client)
  ↓
FastAPI Backend (http://localhost:8080)
```

**State flow:**
```
Upload → Analyzing → Analysis Complete → Dashboard (Analysis + Chat)
                                            ↕
                                     New Analysis (reset)
```

---

## Tech Stack

| Component | Technology | Version |
|---|---|---|
| Framework | Next.js | 16.2.9 |
| Runtime | React | 19.2.4 |
| Language | TypeScript | 5.x |
| CSS | Tailwind CSS | 4.x |
| Build | Turbopack | Built-in |
| Node | — | 22+ (Docker) |

---

## Project Structure

```
frontend/
├── src/
│   ├── app/
│   │   ├── layout.tsx          # Root layout (Inter font, dark theme, SEO meta)
│   │   ├── page.tsx            # Main page — upload hero + two-column dashboard
│   │   └── globals.css         # 1088-line premium CSS design system
│   │
│   ├── components/
│   │   ├── FileUpload.tsx      # Drag-and-drop file upload with progress
│   │   ├── AnalysisView.tsx    # Markdown-to-HTML renderer for analysis
│   │   └── ChatInterface.tsx   # Streaming chat with message bubbles
│   │
│   └── lib/
│       └── api.ts              # Typed API client (analyzeReport, streamChat, checkHealth)
│
├── next.config.ts              # Standalone output mode for Docker
├── postcss.config.mjs          # Tailwind v4 PostCSS plugin
├── tsconfig.json               # TypeScript configuration
├── eslint.config.mjs           # ESLint with Next.js rules
├── package.json                # Dependencies and scripts
├── Dockerfile                  # Multi-stage Node 22 Alpine build
├── .env.local                  # Local dev env (NEXT_PUBLIC_API_URL)
└── .env.local.example          # Environment variable template
```

---

## Application Flow

### State 1: Upload Page (Pre-Analysis)

The initial view shows:
- **Hero section** with gradient title and description
- **FileUpload component** — drag-and-drop zone
- **Feature cards** — Smart Extraction, Risk Classification, Contextual Q&A

### State 2: Dashboard (Post-Analysis)

After successful analysis, the page transitions to a **two-column layout**:
- **Left panel:** `AnalysisView` — scrollable Markdown-rendered analysis
- **Right panel:** `ChatInterface` — streaming chat with suggestions

### State Management

The `page.tsx` (client component) manages four state variables:
```typescript
const [sessionId, setSessionId] = useState<string | null>(null);
const [analysis, setAnalysis] = useState<string>("");
const [filename, setFilename] = useState<string>("");
const [isAnalyzed, setIsAnalyzed] = useState(false);
```

The `isAnalyzed` boolean toggles between the upload page and dashboard views. A "New Analysis" button in the header resets all state.

---

## Pages & Layout

### `layout.tsx` (Root Layout)

- Server component
- Loads **Inter** font (weights 300–800) from Google Fonts
- Sets `<html lang="en" className="dark">`
- SEO metadata: title, description, keywords, authors

### `page.tsx` (Home Page)

- **Client component** (`"use client"`)
- Conditional rendering based on `isAnalyzed` state
- Header with logo, "Powered by Gemini" badge, and "New Analysis" button
- Pre-analysis: `FileUpload` + feature cards
- Post-analysis: `AnalysisView` (left) + `ChatInterface` (right)

---

## Components

### `FileUpload.tsx`

**Purpose:** Drag-and-drop file upload with validation and progress tracking.

**State machine:**
```
idle → validating → uploading → analyzing → idle (success)
                                           → error
```

**Props:**
```typescript
interface FileUploadProps {
  onAnalysisComplete: (response: AnalysisResponse) => void;
  isDisabled?: boolean;
}
```

**Features:**
- Drag-and-drop with `onDragOver`, `onDragLeave`, `onDrop` handlers
- Click-to-browse with hidden `<input type="file">`
- Client-side validation: extension (`.pdf`, `.txt`), size (50MB), empty file
- Upload progress via `XMLHttpRequest` (not `fetch`, for progress events)
- Visual states: idle (upload icon), processing (spinner), error (X icon + retry)
- Progress bar with analyzing pulse animation

**Validation rules:**
| Check | Details |
|---|---|
| Extension | `.pdf`, `.txt` only |
| MIME type | Warns but doesn't block (lenient) |
| Size | 50MB max |
| Empty | Rejects 0-byte files |

---

### `AnalysisView.tsx`

**Purpose:** Renders the AI-generated Markdown analysis as styled HTML.

**Props:**
```typescript
interface AnalysisViewProps {
  analysis: string;
  filename?: string;
}
```

**Markdown renderer (`renderMarkdown`):**

A custom regex-based Markdown-to-HTML converter that handles:
| Element | Syntax |
|---|---|
| Headings | `#`, `##`, `###` |
| Bold | `**text**` |
| Italic | `*text*` |
| Unordered lists | `- item` or `* item` |
| Ordered lists | `1. item` |
| Horizontal rules | `---` |
| Blockquotes | `> text` |
| Inline code | `` `code` `` |
| Severity emojis | 🔴 🟡 🟢 (wrapped in colored spans) |
| Paragraphs | Auto-wrapped non-block lines |

**HTML is rendered via `dangerouslySetInnerHTML`** with HTML entity escaping applied first.

**Empty state:** Shows document icon with "No Analysis Yet" message.

**Active state**:
- Shows header with filename, "AI Generated" badge, and scrollable content.
- Integrates a **"Download PDF"** action button that triggers `window.print()` to export the report.
- Renders print-only layout elements (corporate banner and confidentiality footer) that remain hidden on screen (`display: none;`) and display only on print view.

---

### `ChatInterface.tsx`

**Purpose:** Real-time streaming chat grounded in the uploaded report.

**Props:**
```typescript
interface ChatInterfaceProps {
  sessionId: string | null;
}
```

**Message model:**
```typescript
interface Message {
  id: string;                    // `user-{timestamp}` or `assistant-{timestamp}`
  role: "user" | "assistant";
  content: string;
  timestamp: Date;
  isStreaming?: boolean;         // True while assistant is generating
}
```

**Features:**

| Feature | Implementation |
|---|---|
| Streaming | `ReadableStream` via `streamChat()` API |
| Auto-scroll | `messagesEndRef.scrollIntoView({ behavior: "smooth" })` |
| Auto-resize textarea | `e.target.style.height = Math.min(scrollHeight, 120)` |
| Send on Enter | `Enter` sends, `Shift+Enter` newline |
| Typing cursor | Blinking `<span className="chat-cursor" />` during streaming |
| Suggestions | 3 pre-built question buttons that populate the input |
| Message Markdown | Bold, italic, code, lists rendered in bubbles |
| Loading state | Spinner on send button, disabled input during streaming |

**Streaming flow:**
1. User sends message → user bubble + empty assistant bubble created
2. `streamChat()` called with `onChunk`, `onError`, `onComplete` callbacks
3. `onChunk` appends text to assistant message via state update
4. `onComplete` sets `isStreaming: false`, removes cursor
5. `onError` shows error in bubble with ⚠️ prefix

**Empty state (no session):** Shows chat icon with "Risk Report Q&A" message.

**Active state:** Shows header with green dot, question counter, messages, suggestions (when no messages), and input bar with disclaimer.

---

## API Client

**File:** `src/lib/api.ts`

### Types

```typescript
interface AnalysisResponse {
  session_id: string;
  analysis: string;
  filename: string;
  created_at: string;
}

interface ChatRequest {
  session_id: string;
  message: string;
}

interface HealthResponse {
  status: string;
  environment: string;
  version: string;
}

interface ApiError {
  detail: string;
}
```

### `analyzeReport(file, userId?, onProgress?) → Promise<AnalysisResponse>`

- Sends `multipart/form-data` via `POST /api/analyze`
- If `onProgress` callback provided: uses **XMLHttpRequest** for upload progress events
- If no callback: uses standard `fetch`
- Error handling: parses `{ detail }` from error responses

### `streamChat(sessionId, message, onChunk, onError?, onComplete?) → Promise<void>`

- Sends JSON via `POST /api/chat/stream`
- Reads response body as `ReadableStream` using `response.body.getReader()`
- Uses `TextDecoder` with `{ stream: true }` for partial chunk decoding
- Calls `onChunk(text)` for each decoded chunk
- Calls `onComplete()` when stream ends
- Calls `onError(message)` on network or HTTP errors

### `checkHealth() → Promise<HealthResponse>`

- Simple `GET /api/health` with JSON response parsing

### Error Handling

Custom `ApiClientError` class with `statusCode` property. The `handleResponse<T>()` helper extracts `detail` from error JSON responses.

---

## Styling & Design System

**File:** `src/app/globals.css` (1088 lines)

### Design Philosophy

- **Premium enterprise dark theme** with glassmorphism effects
- **Curated color palette** using CSS custom properties (not generic colors)
- **Inter font** loaded from Google Fonts
- **Micro-animations** for enhanced user engagement

### CSS Custom Properties

**Colors:**
```css
--bg-primary: #0a0e1a;          /* Deepest background */
--bg-secondary: #111827;        /* Card backgrounds */
--bg-glass: rgba(17, 24, 39, 0.5);  /* Glassmorphism */
--accent-primary: #6366f1;      /* Indigo */
--accent-secondary: #8b5cf6;    /* Violet */
--accent-gradient: linear-gradient(135deg, #6366f1, #8b5cf6, #a78bfa);
--text-primary: #f1f5f9;
--text-secondary: #94a3b8;
--severity-high: #ef4444;       /* Red */
--severity-medium: #f59e0b;     /* Amber */
--severity-low: #22c55e;        /* Green */
```

**Transitions:**
```css
--transition-fast: 150ms cubic-bezier(0.4, 0, 0.2, 1);
--transition-normal: 250ms cubic-bezier(0.4, 0, 0.2, 1);
--transition-slow: 400ms cubic-bezier(0.4, 0, 0.2, 1);
```

### Animations

| Animation | Usage | Effect |
|---|---|---|
| `pulse-dot` | Status indicators | Scale 1→1.3 + opacity fade |
| `spin` | Loading spinners | 360° rotation |
| `analyzing-pulse` | Upload progress | ScaleX 0.3→1 + opacity |
| `messageIn` | Chat messages | translateY(8px→0) + fade in |
| `blink` | Streaming cursor | Opacity 1→0→1 |

### Glassmorphism

Applied to header, chat header, analysis header:
```css
background: var(--bg-glass);
backdrop-filter: blur(20px);
-webkit-backdrop-filter: blur(20px);
```

### Layout System

- **Pre-analysis:** Single column, max-width 800px, centered
- **Post-analysis:** CSS Grid `grid-template-columns: 1fr 1fr` for 50/50 split
- **Full viewport:** `height: calc(100vh - var(--header-height))`

### Print / PDF Layout System

The stylesheet includes a comprehensive `@media print` override block that styles the report for paper output:
- **UI Suppression**: Hides all app headers, navigation toggle buttons, sidebars, upload components, and chat windows.
- **Color Reset**: Inverts the dark theme to a high-contrast corporate white layout (`background: #ffffff; color: #111827;`) for clean ink/toner preservation.
- **Typography & Sizing**: Switches body text to Georgia serif font and sets print margins to `2cm` (optimized for A4/Letter sizes).
- **Severity Pill Badges**: Emojis are styled inside subtle colored outline boxes (red for high, amber for medium, green for low) with standard fonts.
- **Break Helpers**: Directs page-break margins to avoid splits across elements like headings, footer elements, and blockquotes.

### Custom Scrollbars

Applied to analysis content and chat messages:
```css
scrollbar-width: thin;
scrollbar-color: var(--border-primary) transparent;
```

---

## Streaming Implementation

### Backend → Frontend Flow

```
FastAPI StreamingResponse (text/plain, chunked)
    ↓
fetch() → response.body.getReader()
    ↓
ReadableStream loop:
  while (!done) {
    const { done, value } = await reader.read();
    const chunk = decoder.decode(value, { stream: true });
    onChunk(chunk);  // → React state update → re-render
  }
    ↓
Chat bubble content grows in real-time
Blinking cursor shown while isStreaming=true
```

### React State Updates During Streaming

Each chunk triggers:
```typescript
setMessages(prev =>
  prev.map(msg =>
    msg.id === assistantMessageId
      ? { ...msg, content: msg.content + chunk }
      : msg
  )
);
```

This uses functional state updates to avoid stale closures.

---

## SEO & Metadata

**File:** `src/app/layout.tsx`

```typescript
export const metadata: Metadata = {
  title: "Risk Report Analyzer | AI-Powered Underwriting Assessment",
  description: "Upload risk reports and get instant AI-powered underwriting assessments...",
  keywords: ["risk analysis", "underwriting", "insurance", "claims assessment", ...],
  authors: [{ name: "Risk Analyzer Team" }],
};
```

- **Single `<h1>`** in the header: "Risk Report Analyzer"
- **Semantic HTML:** `<header>`, `<main>`, proper heading hierarchy
- **Unique IDs** on interactive elements: `#app-header`, `#file-upload-section`, `#drop-zone`, `#file-input`, `#retry-button`, `#analysis-view`, `#chat-interface`, `#chat-input`, `#send-button`

---

## Responsive Design

### Breakpoints

| Breakpoint | Behavior |
|---|---|
| > 1024px | Two-column dashboard (50/50 grid) |
| ≤ 1024px | Stacked: analysis (50vh) + chat (50vh); single-column feature cards |
| ≤ 640px | Reduced font sizes, hidden header badge, tighter padding |

### Key responsive rules:
```css
@media (max-width: 1024px) {
  .dashboard-layout { grid-template-columns: 1fr; }
  .dashboard-panel-left { max-height: 50vh; }
  .dashboard-panel-right { height: 50vh; }
  .feature-cards { grid-template-columns: 1fr; }
}

@media (max-width: 640px) {
  .hero-title { font-size: 28px; }
  .header-badge { display: none; }
}
```

---

## Docker & Deployment

**File:** `Dockerfile`

### Multi-stage build:

1. **`deps` stage** — `node:22-alpine`, `npm ci --only=production`
2. **`builder` stage** — `node:22-alpine`, `npm ci` (all deps), `npm run build`
3. **`runner` stage** — `node:22-alpine`, copies standalone output

### Key settings:
- **Output mode:** `standalone` (configured in `next.config.ts`)
- **Port:** 8080 (Cloud Run default)
- **Non-root user:** `nextjs` (uid 1001)
- **Build arg:** `NEXT_PUBLIC_API_URL` for backend URL injection

### Build & run:
```bash
docker build \
  --build-arg NEXT_PUBLIC_API_URL=https://your-backend-url \
  -t risk-analyzer-frontend .

docker run -p 3000:8080 risk-analyzer-frontend
```

---

## Configuration

### `next.config.ts`

```typescript
const nextConfig: NextConfig = {
  output: "standalone",  // Required for Docker deployment
};
```

### Environment Variables

| Variable | Default | Description |
|---|---|---|
| `NEXT_PUBLIC_API_URL` | `http://localhost:8080` | Backend API base URL |

### `package.json` Scripts

| Script | Command |
|---|---|
| `dev` | `next dev` |
| `build` | `next build` |
| `start` | `next start` |
| `lint` | `eslint` |

---

## Getting Started

```bash
cd frontend

# 1. Create environment file
cp .env.local.example .env.local
# Edit .env.local if backend is not on localhost:8080

# 2. Install dependencies
npm install

# 3. Run development server
npm run dev
# Opens at http://localhost:3000

# 4. Build for production (optional)
npm run build
npm start
```

### Prerequisites

- **Node.js 22+** (for Next.js 16 compatibility)
- **Backend running** at `NEXT_PUBLIC_API_URL` (default: `http://localhost:8080`)
