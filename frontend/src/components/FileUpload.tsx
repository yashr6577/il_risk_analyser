"use client";

import React, { useCallback, useState, useRef } from "react";
import { analyzeReport, AnalysisResponse } from "@/lib/api";

// ── Types ───────────────────────────────────────────────────────────────────

interface FileUploadProps {
  onAnalysisComplete: (response: AnalysisResponse) => void;
  isDisabled?: boolean;
}

type UploadState = "idle" | "validating" | "uploading" | "analyzing" | "error";

// ── Component ───────────────────────────────────────────────────────────────

export default function FileUpload({
  onAnalysisComplete,
  isDisabled = false,
}: FileUploadProps) {
  const [uploadState, setUploadState] = useState<UploadState>("idle");
  const [progress, setProgress] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [dragOver, setDragOver] = useState(false);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  // ── Validation ──────────────────────────────────────────────────────

  const ALLOWED_TYPES = [
    "application/pdf",
    "text/plain",
  ];
  const ALLOWED_EXTENSIONS = [".pdf", ".txt"];
  const MAX_SIZE_MB = 50;
  const MAX_SIZE_BYTES = MAX_SIZE_MB * 1024 * 1024;

  const validateFile = (file: File): string | null => {
    // Check file extension
    const ext = file.name.toLowerCase().split(".").pop();
    if (!ext || !ALLOWED_EXTENSIONS.includes(`.${ext}`)) {
      return `Invalid file type. Allowed: ${ALLOWED_EXTENSIONS.join(", ")}`;
    }

    // Check MIME type (lenient — some systems report differently)
    if (file.type && !ALLOWED_TYPES.includes(file.type)) {
      // Only warn, don't block — extension check is more reliable
      console.warn(`Unexpected MIME type: ${file.type}`);
    }

    // Check file size
    if (file.size > MAX_SIZE_BYTES) {
      return `File size exceeds ${MAX_SIZE_MB}MB limit`;
    }

    if (file.size === 0) {
      return "File is empty";
    }

    return null;
  };

  // ── Upload Handler ──────────────────────────────────────────────────

  const handleUpload = useCallback(
    async (file: File) => {
      setError(null);
      setSelectedFile(file);

      // Validate
      setUploadState("validating");
      const validationError = validateFile(file);
      if (validationError) {
        setError(validationError);
        setUploadState("error");
        return;
      }

      // Upload and analyze
      setUploadState("uploading");
      setProgress(0);

      try {
        const response = await analyzeReport(
          file,
          "user_default",
          (uploadProgress) => {
            setProgress(uploadProgress);
            if (uploadProgress >= 100) {
              setUploadState("analyzing");
            }
          }
        );

        setUploadState("idle");
        setProgress(100);
        onAnalysisComplete(response);
      } catch (err) {
        const message =
          err instanceof Error ? err.message : "Upload failed. Please try again.";
        setError(message);
        setUploadState("error");
      }
    },
    [onAnalysisComplete]
  );

  // ── Drag & Drop ────────────────────────────────────────────────────

  const handleDragOver = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setDragOver(true);
  }, []);

  const handleDragLeave = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setDragOver(false);
  }, []);

  const handleDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      e.stopPropagation();
      setDragOver(false);

      const files = e.dataTransfer.files;
      if (files.length > 0) {
        handleUpload(files[0]);
      }
    },
    [handleUpload]
  );

  const handleFileSelect = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      const files = e.target.files;
      if (files && files.length > 0) {
        handleUpload(files[0]);
      }
    },
    [handleUpload]
  );

  const handleRetry = () => {
    setError(null);
    setUploadState("idle");
    setProgress(0);
    setSelectedFile(null);
    if (fileInputRef.current) {
      fileInputRef.current.value = "";
    }
  };

  // ── State Messages ─────────────────────────────────────────────────

  const getStatusMessage = (): string => {
    switch (uploadState) {
      case "validating":
        return "Validating file...";
      case "uploading":
        return `Uploading... ${progress}%`;
      case "analyzing":
        return "Analyzing report with Gemini AI... This may take a moment.";
      case "error":
        return error || "An error occurred";
      default:
        return "";
    }
  };

  const isProcessing =
    uploadState === "validating" ||
    uploadState === "uploading" ||
    uploadState === "analyzing";

  // ── Render ─────────────────────────────────────────────────────────

  return (
    <div className="file-upload-container" id="file-upload-section">
      {/* Drop Zone */}
      <div
        id="drop-zone"
        className={`drop-zone ${dragOver ? "drag-over" : ""} ${isProcessing ? "processing" : ""} ${isDisabled ? "disabled" : ""}`}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onDrop={isDisabled || isProcessing ? undefined : handleDrop}
        onClick={() =>
          !isDisabled && !isProcessing && fileInputRef.current?.click()
        }
      >
        <input
          ref={fileInputRef}
          id="file-input"
          type="file"
          accept=".pdf,.txt"
          onChange={handleFileSelect}
          className="file-input-hidden"
          disabled={isDisabled || isProcessing}
        />

        {/* Icon */}
        <div className="upload-icon">
          {isProcessing ? (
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
          ) : uploadState === "error" ? (
            <svg
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
            >
              <circle cx="12" cy="12" r="10" />
              <line x1="15" y1="9" x2="9" y2="15" />
              <line x1="9" y1="9" x2="15" y2="15" />
            </svg>
          ) : (
            <svg
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
            >
              <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
              <polyline points="17 8 12 3 7 8" />
              <line x1="12" y1="3" x2="12" y2="15" />
            </svg>
          )}
        </div>

        {/* Text */}
        <div className="upload-text">
          {isProcessing ? (
            <>
              <p className="upload-title">{getStatusMessage()}</p>
              {selectedFile && (
                <p className="upload-subtitle">{selectedFile.name}</p>
              )}
            </>
          ) : uploadState === "error" ? (
            <>
              <p className="upload-title error-text">{error}</p>
              <button
                id="retry-button"
                className="retry-button"
                onClick={(e) => {
                  e.stopPropagation();
                  handleRetry();
                }}
              >
                Try Again
              </button>
            </>
          ) : (
            <>
              <p className="upload-title">
                Drop your risk report here, or{" "}
                <span className="browse-link">browse</span>
              </p>
              <p className="upload-subtitle">
                Supports PDF and TXT files up to {MAX_SIZE_MB}MB
              </p>
            </>
          )}
        </div>

        {/* Progress Bar */}
        {isProcessing && (
          <div className="progress-container">
            <div className="progress-bar">
              <div
                className="progress-fill"
                style={{
                  width: `${uploadState === "analyzing" ? 100 : progress}%`,
                }}
              />
            </div>
            {uploadState === "analyzing" && (
              <div className="analyzing-pulse" />
            )}
          </div>
        )}
      </div>
    </div>
  );
}
