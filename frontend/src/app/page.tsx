"use client";

import React, { useState } from "react";
import FileUpload from "@/components/FileUpload";
import AnalysisView from "@/components/AnalysisView";
import ChatInterface from "@/components/ChatInterface";
import { AnalysisResponse } from "@/lib/api";

export default function HomePage() {
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [analysis, setAnalysis] = useState<string>("");
  const [filename, setFilename] = useState<string>("");
  const [isAnalyzed, setIsAnalyzed] = useState(false);

  const handleAnalysisComplete = (response: AnalysisResponse) => {
    setSessionId(response.session_id);
    setAnalysis(response.analysis);
    setFilename(response.filename);
    setIsAnalyzed(true);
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

      {/* ── Main Content ────────────────────────────────────────────── */}
      <main className="app-main">
        {!isAnalyzed ? (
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
              <ChatInterface sessionId={sessionId} />
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
