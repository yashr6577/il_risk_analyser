"use client";

import React, { useState, useEffect, useCallback } from "react";
import FileUpload from "@/components/FileUpload";
import AnalysisView from "@/components/AnalysisView";
import ChatInterface from "@/components/ChatInterface";
import {
  AnalysisResponse,
  listSessions,
  getSession,
  deleteSession,
  SessionSummaryResponse,
} from "@/lib/api";

interface Message {
  id: string;
  role: "user" | "assistant";
  content: string;
  timestamp: Date;
}

export default function HomePage() {
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [analysis, setAnalysis] = useState<string>("");
  const [filename, setFilename] = useState<string>("");
  const [isAnalyzed, setIsAnalyzed] = useState(false);
  const [chatMessages, setChatMessages] = useState<Message[]>([]);

  // Session History State
  const [sessions, setSessions] = useState<SessionSummaryResponse[]>([]);
  const [isHistoryOpen, setIsHistoryOpen] = useState(false);
  const [isLoadingSessions, setIsLoadingSessions] = useState(false);
  const [isLoadingDetail, setIsLoadingDetail] = useState(false);

  const fetchSessions = useCallback(async () => {
    setIsLoadingSessions(true);
    try {
      const data = await listSessions("anonymous");
      setSessions(data);
    } catch (error) {
      console.error("Failed to fetch sessions:", error);
    } finally {
      setIsLoadingSessions(false);
    }
  }, []);

  useEffect(() => {
    if (isHistoryOpen) {
      fetchSessions();
    }
  }, [isHistoryOpen, fetchSessions]);

  const handleAnalysisComplete = (response: AnalysisResponse) => {
    setSessionId(response.session_id);
    setAnalysis(response.analysis);
    setFilename(response.filename);
    setChatMessages([]);
    setIsAnalyzed(true);
  };

  const handleLoadSession = async (sid: string) => {
    setIsLoadingDetail(true);
    try {
      const details = await getSession(sid);
      setSessionId(details.session_id);
      setAnalysis(details.analysis);
      setFilename(details.filename);
      setIsAnalyzed(true);

      // Map chat messages
      const mapped = details.chat_history.map((msg, index) => ({
        id: `${msg.role}-${index}-${Date.now()}`,
        role: msg.role,
        content: msg.content,
        timestamp: new Date(msg.timestamp),
      }));
      setChatMessages(mapped);
    } catch (error) {
      console.error("Failed to load session:", error);
      alert("Failed to load session. Please try again.");
    } finally {
      setIsLoadingDetail(false);
    }
  };

  const handleDeleteSession = async (sid: string) => {
    if (!confirm("Are you sure you want to delete this session?")) return;
    try {
      await deleteSession(sid);
      // Remove from list
      setSessions((prev) => prev.filter((s) => s.session_id !== sid));

      // Reset dashboard if the deleted session is currently active
      if (sessionId === sid) {
        setSessionId(null);
        setAnalysis("");
        setFilename("");
        setIsAnalyzed(false);
        setChatMessages([]);
      }
    } catch (error) {
      console.error("Failed to delete session:", error);
      alert("Failed to delete session.");
    }
  };

  return (
    <div className="app-layout">
      {/* ── Top Navigation ──────────────────────────────────────────── */}
      <header className="app-header" id="app-header">
        <div className="header-left">
          <div className="header-logo">
            <svg
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              className="logo-icon"
            >
              <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
            </svg>
            <div>
              <h1 className="header-title">Risk Report Analyzer</h1>
              <p className="header-subtitle">
                AI-Powered Underwriting Assessment
              </p>
            </div>
          </div>
        </div>
        <div className="header-right">
          <button
            className={`history-toggle-btn ${isHistoryOpen ? "active" : ""}`}
            onClick={() => setIsHistoryOpen(!isHistoryOpen)}
            title="Toggle Session History"
          >
            <svg
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
            >
              <circle cx="12" cy="12" r="10" />
              <polyline points="12 6 12 12 16 14" />
            </svg>
            History
          </button>
          <div className="header-badge">
            <span className="badge-dot" />
            Powered by Gemini
          </div>
          {isAnalyzed && (
            <button
              className="new-analysis-btn"
              onClick={() => {
                setSessionId(null);
                setAnalysis("");
                setFilename("");
                setIsAnalyzed(false);
                setChatMessages([]);
              }}
            >
              <svg
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
              >
                <line x1="12" y1="5" x2="12" y2="19" />
                <line x1="5" y1="12" x2="19" y2="12" />
              </svg>
              New Analysis
            </button>
          )}
        </div>
      </header>

      {/* ── Outer container to hold sidebar and main content side-by-side ── */}
      <div className="app-container">
        {/* ── Collapsible History Sidebar ─────────────────────────────── */}
        {isHistoryOpen && (
          <aside className="history-sidebar">
            <div className="sidebar-header">
              <h3>History</h3>
              <button
                className="close-sidebar-btn"
                onClick={() => setIsHistoryOpen(false)}
              >
                <svg
                  viewBox="0 0 24 24"
                  fill="none"
                  stroke="currentColor"
                  strokeWidth="2"
                >
                  <line x1="18" y1="6" x2="6" y2="18" />
                  <line x1="6" y1="6" x2="18" y2="18" />
                </svg>
              </button>
            </div>
            <div className="sidebar-content">
              {isLoadingSessions ? (
                <div className="sidebar-loading">
                  <svg
                    className="spinner-icon-sm"
                    viewBox="0 0 24 24"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="2"
                  >
                    <circle cx="12" cy="12" r="10" opacity="0.25" />
                    <path d="M12 2a10 10 0 0 1 10 10" strokeLinecap="round" />
                  </svg>
                  <span>Loading history...</span>
                </div>
              ) : sessions.length === 0 ? (
                <div className="sidebar-empty">
                  <span>No previous uploads</span>
                </div>
              ) : (
                <div className="session-list">
                  {sessions.map((session) => (
                    <div
                      key={session.session_id}
                      className={`session-item ${
                        sessionId === session.session_id ? "active" : ""
                      }`}
                    >
                      <div
                        className="session-info"
                        onClick={() => handleLoadSession(session.session_id)}
                      >
                        <span className="session-filename">
                          {session.filename || "Unnamed Report"}
                        </span>
                        <span className="session-date">
                          {new Date(session.created_at).toLocaleDateString()}
                        </span>
                      </div>
                      <button
                        className="delete-session-btn"
                        onClick={() => handleDeleteSession(session.session_id)}
                        title="Delete Session"
                      >
                        <svg
                          viewBox="0 0 24 24"
                          fill="none"
                          stroke="currentColor"
                          strokeWidth="2"
                        >
                          <polyline points="3 6 5 6 21 6" />
                          <path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2" />
                          <line x1="10" y1="11" x2="10" y2="17" />
                          <line x1="14" y1="11" x2="14" y2="17" />
                        </svg>
                      </button>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </aside>
        )}

        {/* ── Main Content ────────────────────────────────────────────── */}
        <main className="app-main">
          {isLoadingDetail ? (
            <div className="session-loading-overlay">
              <svg
                className="spinner-icon"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
              >
                <circle cx="12" cy="12" r="10" opacity="0.25" />
                <path d="M12 2a10 10 0 0 1 10 10" strokeLinecap="round" />
              </svg>
              <span>Restoring session data...</span>
            </div>
          ) : !isAnalyzed ? (
            /* ── Upload State ─────────────────────────────────────────── */
            <div className="upload-page">
              <div className="upload-hero">
                <div className="hero-glow" />
                <h2 className="hero-title">
                  Analyze Risk Reports with
                  <span className="hero-highlight"> AI Precision</span>
                </h2>
                <p className="hero-description">
                  Upload your property or motor insurance risk report and receive
                  a comprehensive underwriting assessment in seconds. Ask
                  follow-up questions grounded entirely in the report data.
                </p>
              </div>
              <FileUpload onAnalysisComplete={handleAnalysisComplete} />

              {/* Feature Cards */}
              <div className="feature-cards">
                <div className="feature-card">
                  <div className="feature-icon feature-icon-1">
                    <svg
                      viewBox="0 0 24 24"
                      fill="none"
                      stroke="currentColor"
                      strokeWidth="2"
                    >
                      <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
                      <polyline points="14 2 14 8 20 8" />
                      <line x1="16" y1="13" x2="8" y2="13" />
                      <line x1="16" y1="17" x2="8" y2="17" />
                    </svg>
                  </div>
                  <h3>Smart Extraction</h3>
                  <p>
                    Automatically extracts and processes content from PDF and TXT
                    risk reports with full text preservation.
                  </p>
                </div>
                <div className="feature-card">
                  <div className="feature-icon feature-icon-2">
                    <svg
                      viewBox="0 0 24 24"
                      fill="none"
                      stroke="currentColor"
                      strokeWidth="2"
                    >
                      <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
                    </svg>
                  </div>
                  <h3>Risk Classification</h3>
                  <p>
                    AI-powered severity classification into High, Medium, and Low
                    risk categories with detailed justification.
                  </p>
                </div>
                <div className="feature-card">
                  <div className="feature-icon feature-icon-3">
                    <svg
                      viewBox="0 0 24 24"
                      fill="none"
                      stroke="currentColor"
                      strokeWidth="2"
                    >
                      <path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z" />
                    </svg>
                  </div>
                  <h3>Contextual Q&A</h3>
                  <p>
                    Ask follow-up questions grounded entirely in the report.
                    Responses reference specific sections and data points.
                  </p>
                </div>
              </div>
            </div>
          ) : (
            /* ── Analysis Dashboard ───────────────────────────────────── */
            <div className="dashboard-layout">
              {/* Left Panel — Analysis */}
              <div className="dashboard-panel dashboard-panel-left">
                <AnalysisView analysis={analysis} filename={filename} />
              </div>

              {/* Right Panel — Chat */}
              <div className="dashboard-panel dashboard-panel-right">
                <ChatInterface
                  sessionId={sessionId}
                  initialMessages={chatMessages}
                />
              </div>
            </div>
          )}
        </main>
      </div>
    </div>
  );
}
