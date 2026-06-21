"use client";

import React, { useState, useRef, useCallback, useEffect } from "react";
import { streamChat } from "@/lib/api";

// ── Types ───────────────────────────────────────────────────────────────────

interface Message {
  id: string;
  role: "user" | "assistant";
  content: string;
  timestamp: Date;
  isStreaming?: boolean;
}

interface ChatInterfaceProps {
  sessionId: string | null;
  initialMessages?: Message[];
}

// ── Component ───────────────────────────────────────────────────────────────

export default function ChatInterface({ sessionId, initialMessages = [] }: ChatInterfaceProps) {
  const [messages, setMessages] = useState<Message[]>(initialMessages);

  useEffect(() => {
    setMessages(initialMessages);
  }, [initialMessages]);
  const [inputValue, setInputValue] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);

  // ── Auto-scroll ─────────────────────────────────────────────────────

  const scrollToBottom = useCallback(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, []);

  useEffect(() => {
    scrollToBottom();
  }, [messages, scrollToBottom]);

  // ── Auto-resize textarea ────────────────────────────────────────────

  const handleInputChange = (e: React.ChangeEvent<HTMLTextAreaElement>) => {
    setInputValue(e.target.value);
    // Auto-resize
    e.target.style.height = "auto";
    e.target.style.height = `${Math.min(e.target.scrollHeight, 120)}px`;
  };

  // ── Send Message ────────────────────────────────────────────────────

  const sendMessage = useCallback(async () => {
    if (!inputValue.trim() || !sessionId || isLoading) return;

    const userMessage: Message = {
      id: `user-${Date.now()}`,
      role: "user",
      content: inputValue.trim(),
      timestamp: new Date(),
    };

    const assistantMessageId = `assistant-${Date.now()}`;
    const assistantMessage: Message = {
      id: assistantMessageId,
      role: "assistant",
      content: "",
      timestamp: new Date(),
      isStreaming: true,
    };

    setMessages((prev) => [...prev, userMessage, assistantMessage]);
    setInputValue("");
    setIsLoading(true);

    // Reset textarea height
    if (inputRef.current) {
      inputRef.current.style.height = "auto";
    }

    await streamChat(
      sessionId,
      userMessage.content,
      // onChunk
      (chunk: string) => {
        setMessages((prev) =>
          prev.map((msg) =>
            msg.id === assistantMessageId
              ? { ...msg, content: msg.content + chunk }
              : msg
          )
        );
      },
      // onError
      (error: string) => {
        setMessages((prev) =>
          prev.map((msg) =>
            msg.id === assistantMessageId
              ? {
                  ...msg,
                  content: `⚠️ ${error}`,
                  isStreaming: false,
                }
              : msg
          )
        );
        setIsLoading(false);
      },
      // onComplete
      () => {
        setMessages((prev) =>
          prev.map((msg) =>
            msg.id === assistantMessageId
              ? { ...msg, isStreaming: false }
              : msg
          )
        );
        setIsLoading(false);
      }
    );
  }, [inputValue, sessionId, isLoading]);

  // ── Keyboard Handler ────────────────────────────────────────────────

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  // ── Simple Markdown for messages ────────────────────────────────────

  const renderMessageContent = (content: string): string => {
    let html = content;
    // Escape HTML
    html = html.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
    // Bold
    html = html.replace(/\*\*(.+?)\*\*/g, "<strong>$1</strong>");
    // Italic
    html = html.replace(/\*(.+?)\*/g, "<em>$1</em>");
    // Inline code
    html = html.replace(/`([^`]+)`/g, '<code class="msg-code">$1</code>');
    // Lists
    html = html.replace(/^[-*]\s+(.+)$/gm, '<li class="msg-li">$1</li>');
    html = html.replace(/((?:<li class="msg-li">.*<\/li>\n?)+)/g, '<ul class="msg-ul">$1</ul>');
    // Newlines to br
    html = html.replace(/\n/g, "<br />");
    return html;
  };

  // ── Empty State ─────────────────────────────────────────────────────

  if (!sessionId) {
    return (
      <div className="chat-container" id="chat-interface">
        <div className="chat-empty">
          <div className="chat-empty-icon">
            <svg
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.5"
            >
              <path d="M8 12h.01M12 12h.01M16 12h.01M21 12c0 4.418-4.03 8-9 8a9.863 9.863 0 01-4.255-.949L3 20l1.395-3.72C3.512 15.042 3 13.574 3 12c0-4.418 4.03-8 9-8s9 3.582 9 8z" />
            </svg>
          </div>
          <h3 className="chat-empty-title">Risk Report Q&A</h3>
          <p className="chat-empty-description">
            Upload and analyze a report to start asking questions about the
            findings. All responses are grounded in the report content.
          </p>
        </div>
      </div>
    );
  }

  // ── Active Chat ─────────────────────────────────────────────────────

  return (
    <div className="chat-container" id="chat-interface">
      {/* Header */}
      <div className="chat-header">
        <div className="chat-header-left">
          <div className="chat-header-dot" />
          <span className="chat-header-title">Report Q&A</span>
        </div>
        <span className="chat-header-badge">
          {messages.filter((m) => m.role === "user").length} questions
        </span>
      </div>

      {/* Messages */}
      <div className="chat-messages" id="chat-messages">
        {messages.length === 0 && (
          <div className="chat-welcome">
            <p className="chat-welcome-text">
              💡 Ask questions about the analyzed risk report. For example:
            </p>
            <div className="chat-suggestions">
              {[
                "What are the highest severity risks identified?",
                "What mitigation measures are recommended?",
                "Summarize the financial exposure assessment.",
              ].map((suggestion, idx) => (
                <button
                  key={idx}
                  className="chat-suggestion-btn"
                  onClick={() => {
                    setInputValue(suggestion);
                    inputRef.current?.focus();
                  }}
                >
                  {suggestion}
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((message) => (
          <div
            key={message.id}
            className={`chat-message ${message.role === "user" ? "chat-message-user" : "chat-message-assistant"}`}
          >
            {/* Avatar */}
            <div
              className={`chat-avatar ${message.role === "user" ? "chat-avatar-user" : "chat-avatar-assistant"}`}
            >
              {message.role === "user" ? (
                <svg viewBox="0 0 24 24" fill="currentColor">
                  <path d="M12 12c2.21 0 4-1.79 4-4s-1.79-4-4-4-4 1.79-4 4 1.79 4 4 4zm0 2c-2.67 0-8 1.34-8 4v2h16v-2c0-2.66-5.33-4-8-4z" />
                </svg>
              ) : (
                <svg viewBox="0 0 24 24" fill="currentColor">
                  <path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm-2 15l-5-5 1.41-1.41L10 14.17l7.59-7.59L19 8l-9 9z" />
                </svg>
              )}
            </div>

            {/* Bubble */}
            <div
              className={`chat-bubble ${message.role === "user" ? "chat-bubble-user" : "chat-bubble-assistant"}`}
            >
              <div
                className="chat-bubble-content"
                dangerouslySetInnerHTML={{
                  __html: renderMessageContent(message.content),
                }}
              />
              {message.isStreaming && (
                <span className="chat-cursor" />
              )}
            </div>
          </div>
        ))}

        <div ref={messagesEndRef} />
      </div>

      {/* Input */}
      <div className="chat-input-container">
        <div className="chat-input-wrapper">
          <textarea
            ref={inputRef}
            id="chat-input"
            className="chat-input"
            placeholder="Ask a question about the report..."
            value={inputValue}
            onChange={handleInputChange}
            onKeyDown={handleKeyDown}
            disabled={isLoading}
            rows={1}
          />
          <button
            id="send-button"
            className={`chat-send-btn ${!inputValue.trim() || isLoading ? "disabled" : ""}`}
            onClick={sendMessage}
            disabled={!inputValue.trim() || isLoading}
          >
            {isLoading ? (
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
            ) : (
              <svg viewBox="0 0 24 24" fill="currentColor">
                <path d="M2.01 21L23 12 2.01 3 2 10l15 2-15 2z" />
              </svg>
            )}
          </button>
        </div>
        <p className="chat-disclaimer">
          Responses are strictly based on the uploaded report content.
        </p>
      </div>
    </div>
  );
}
