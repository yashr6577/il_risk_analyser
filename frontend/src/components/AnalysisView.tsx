"use client";

import React, { useMemo } from "react";

// ── Types ───────────────────────────────────────────────────────────────────

interface AnalysisViewProps {
  analysis: string;
  filename?: string;
}

// ── Simple Markdown Renderer ────────────────────────────────────────────────

function renderMarkdown(text: string): string {
  let html = text;

  // Escape HTML entities first (but preserve our own tags)
  html = html
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");

  // Headings (## and ###)
  html = html.replace(
    /^### (.+)$/gm,
    '<h3 class="analysis-h3">$1</h3>'
  );
  html = html.replace(
    /^## (.+)$/gm,
    '<h2 class="analysis-h2">$1</h2>'
  );
  html = html.replace(
    /^# (.+)$/gm,
    '<h1 class="analysis-h1">$1</h1>'
  );

  // Bold
  html = html.replace(
    /\*\*(.+?)\*\*/g,
    '<strong>$1</strong>'
  );

  // Italic
  html = html.replace(
    /\*(.+?)\*/g,
    '<em>$1</em>'
  );

  // Unordered lists
  html = html.replace(
    /^[\s]*[-*]\s+(.+)$/gm,
    '<li class="analysis-li">$1</li>'
  );

  // Wrap consecutive <li> elements in <ul>
  html = html.replace(
    /((?:<li class="analysis-li">.*<\/li>\n?)+)/g,
    '<ul class="analysis-ul">$1</ul>'
  );

  // Numbered lists
  html = html.replace(
    /^\d+\.\s+(.+)$/gm,
    '<li class="analysis-li-ordered">$1</li>'
  );
  html = html.replace(
    /((?:<li class="analysis-li-ordered">.*<\/li>\n?)+)/g,
    '<ol class="analysis-ol">$1</ol>'
  );

  // Horizontal rules
  html = html.replace(/^---+$/gm, '<hr class="analysis-hr" />');

  // Blockquotes
  html = html.replace(
    /^&gt;\s+(.+)$/gm,
    '<blockquote class="analysis-blockquote">$1</blockquote>'
  );

  // Code blocks (inline)
  html = html.replace(
    /`([^`]+)`/g,
    '<code class="analysis-code">$1</code>'
  );

  // Emoji indicators for severity
  html = html.replace(/🔴/g, '<span class="severity-high">🔴</span>');
  html = html.replace(/🟡/g, '<span class="severity-medium">🟡</span>');
  html = html.replace(/🟢/g, '<span class="severity-low">🟢</span>');

  // Paragraphs — wrap lines not already wrapped in block elements
  html = html.replace(
    /^(?!<[hluobd]|<li|<hr|<blockquote)(.+)$/gm,
    '<p class="analysis-p">$1</p>'
  );

  // Clean up empty paragraphs
  html = html.replace(/<p class="analysis-p"><\/p>/g, "");

  return html;
}

// ── Component ───────────────────────────────────────────────────────────────

export default function AnalysisView({ analysis, filename }: AnalysisViewProps) {
  const renderedHtml = useMemo(() => renderMarkdown(analysis), [analysis]);

  if (!analysis) {
    return (
      <div className="analysis-empty" id="analysis-empty-state">
        <div className="analysis-empty-icon">
          <svg
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="1.5"
          >
            <path d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
          </svg>
        </div>
        <h3 className="analysis-empty-title">No Analysis Yet</h3>
        <p className="analysis-empty-description">
          Upload a risk report to generate a comprehensive underwriting analysis
          powered by Gemini AI.
        </p>
      </div>
    );
  }

  return (
    <div className="analysis-container" id="analysis-view">
      {/* Header */}
      <div className="analysis-header">
        <div className="analysis-header-left">
          <svg
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
            className="analysis-header-icon"
          >
            <path d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
          </svg>
          <div>
            <h2 className="analysis-header-title">Risk Analysis Report</h2>
            {filename && (
              <span className="analysis-header-filename">{filename}</span>
            )}
          </div>
        </div>
        <div className="analysis-header-actions">
          <button
            className="download-pdf-btn"
            onClick={() => window.print()}
            title="Download PDF Report"
          >
            <svg
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
            >
              <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
              <polyline points="7 10 12 15 17 10" />
              <line x1="12" y1="15" x2="12" y2="3" />
            </svg>
            Download PDF
          </button>
          <div className="analysis-badge">
            <span className="analysis-badge-dot" />
            AI Generated
          </div>
        </div>
      </div>

      {/* Print-Only Premium Corporate Header Banner */}
      <div className="print-only-banner">
        <div className="print-banner-logo">
          <svg
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
            className="print-logo-icon"
          >
            <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
          </svg>
          <div className="print-banner-title-group">
            <span className="print-banner-title">Risk Report Analyzer</span>
            <span className="print-banner-subtitle">Automated Underwriting & Risk Assessment System</span>
          </div>
        </div>
        <hr className="print-banner-divider" />
        <div className="print-metadata-grid">
          <div><strong>Document:</strong> {filename || "Unnamed Report"}</div>
          <div><strong>Generated on:</strong> {new Date().toLocaleString()}</div>
          <div><strong>Source Model:</strong> Gemini 2.5 Pro (ADK Agent)</div>
          <div><strong>Assessment Status:</strong> AI-Completed</div>
        </div>
      </div>

      {/* Content */}
      <div
        className="analysis-content"
        id="analysis-content"
        dangerouslySetInnerHTML={{ __html: renderedHtml }}
      />

      {/* Print-Only Corporate Footer */}
      <div className="print-only-footer">
        <hr className="print-footer-divider" />
        <div className="print-footer-content">
          <span>Confidential Underwriting Assessment Report — Risk Report Analyzer (Gemini AI Powered)</span>
          <span>RESTRICTED USE</span>
        </div>
      </div>
    </div>
  );
}
