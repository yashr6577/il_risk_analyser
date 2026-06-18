"""
Report parser service.

Handles PDF and TXT file extraction, text cleaning, and chunking
for contextual retrieval during chat conversations.
"""

from __future__ import annotations

import io
import logging
import re
import unicodedata
from typing import BinaryIO

from PyPDF2 import PdfReader

from app.config import get_settings

logger = logging.getLogger(__name__)


class ReportParser:
    """Extracts and chunks text from PDF and TXT risk reports."""

    ALLOWED_EXTENSIONS = {".pdf", ".txt"}
    ALLOWED_MIME_TYPES = {"application/pdf", "text/plain"}

    def __init__(self) -> None:
        settings = get_settings()
        self.chunk_size = settings.chunk_size
        self.chunk_overlap = settings.chunk_overlap
        self.max_file_size = settings.max_file_size_bytes

    # ── Public API ───────────────────────────────────────────────────────

    def validate_file(self, filename: str, content_type: str | None, file_size: int) -> tuple[bool, str]:
        """
        Validate uploaded file against size, type, and extension constraints.

        Returns:
            Tuple of (is_valid, error_message).
        """
        # Check file size
        if file_size > self.max_file_size:
            max_mb = self.max_file_size // (1024 * 1024)
            return False, f"File size exceeds maximum allowed size of {max_mb}MB"

        # Check extension
        ext = self._get_extension(filename)
        if ext not in self.ALLOWED_EXTENSIONS:
            return False, f"Unsupported file type '{ext}'. Allowed: {', '.join(self.ALLOWED_EXTENSIONS)}"

        # Check MIME type if provided
        if content_type and content_type not in self.ALLOWED_MIME_TYPES:
            # Be lenient with MIME type — some systems report differently
            logger.warning(
                "Unexpected MIME type '%s' for file '%s', proceeding based on extension",
                content_type,
                filename,
            )

        return True, ""

    def extract_text(self, file_content: bytes, filename: str) -> str:
        """
        Extract clean UTF-8 text from a PDF or TXT file.

        Args:
            file_content: Raw file bytes.
            filename: Original filename (used to determine type).

        Returns:
            Cleaned text content.

        Raises:
            ValueError: If the file cannot be processed.
        """
        ext = self._get_extension(filename)

        try:
            if ext == ".pdf":
                text = self._extract_pdf(file_content)
            elif ext == ".txt":
                text = self._extract_txt(file_content)
            else:
                raise ValueError(f"Unsupported file extension: {ext}")
        except Exception as e:
            logger.error("Failed to extract text from '%s': %s", filename, str(e))
            raise ValueError(f"Failed to process file '{filename}': {str(e)}") from e

        cleaned = self._clean_text(text)

        if not cleaned.strip():
            raise ValueError(f"No readable text found in '{filename}'")

        logger.info(
            "Extracted %d characters from '%s'",
            len(cleaned),
            filename,
        )
        return cleaned

    def chunk_text(self, text: str) -> list[str]:
        """
        Split text into overlapping chunks for contextual retrieval.

        Uses a sliding window approach with configurable chunk size
        and overlap to maintain context continuity between chunks.

        Args:
            text: Full report text.

        Returns:
            List of text chunks.
        """
        if not text.strip():
            return []

        chunks: list[str] = []
        start = 0
        text_length = len(text)

        while start < text_length:
            end = start + self.chunk_size

            # Try to break at sentence boundary
            if end < text_length:
                # Look for sentence-ending punctuation near the end
                boundary = self._find_sentence_boundary(text, end)
                if boundary > start:
                    end = boundary

            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)

            # Move forward by chunk_size minus overlap
            start += self.chunk_size - self.chunk_overlap

        logger.info("Split text into %d chunks (size=%d, overlap=%d)", len(chunks), self.chunk_size, self.chunk_overlap)
        return chunks

    # ── Private Helpers ──────────────────────────────────────────────────

    def _extract_pdf(self, content: bytes) -> str:
        """Extract text from PDF bytes, preserving page order."""
        reader = PdfReader(io.BytesIO(content))
        pages: list[str] = []

        for page_num, page in enumerate(reader.pages, start=1):
            page_text = page.extract_text()
            if page_text:
                pages.append(f"[Page {page_num}]\n{page_text}")

        if not pages:
            raise ValueError("PDF contains no extractable text (may be scanned/image-based)")

        return "\n\n".join(pages)

    def _extract_txt(self, content: bytes) -> str:
        """Extract text from TXT bytes with encoding detection."""
        # Try UTF-8 first, then fall back to latin-1
        for encoding in ("utf-8", "utf-8-sig", "latin-1", "cp1252"):
            try:
                return content.decode(encoding)
            except (UnicodeDecodeError, ValueError):
                continue
        # Last resort: decode with error replacement
        return content.decode("utf-8", errors="replace")

    def _clean_text(self, text: str) -> str:
        """Clean and normalize extracted text."""
        # Normalize unicode characters
        text = unicodedata.normalize("NFKC", text)

        # Replace multiple whitespace with single space (preserve newlines)
        text = re.sub(r"[^\S\n]+", " ", text)

        # Replace 3+ consecutive newlines with double newline
        text = re.sub(r"\n{3,}", "\n\n", text)

        # Remove null bytes and control characters (keep newlines and tabs)
        text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", text)

        return text.strip()

    def _find_sentence_boundary(self, text: str, position: int) -> int:
        """Find the nearest sentence boundary near the given position."""
        # Search within a window around the position
        search_window = 100
        start = max(position - search_window, 0)
        end = min(position + search_window, len(text))

        segment = text[start:end]

        # Find sentence-ending punctuation followed by space or newline
        best_pos = -1
        for match in re.finditer(r'[.!?]\s', segment):
            abs_pos = start + match.end()
            if abs_pos <= position + search_window:
                best_pos = abs_pos

        return best_pos if best_pos > 0 else position

    @staticmethod
    def _get_extension(filename: str) -> str:
        """Get lowercase file extension."""
        if "." in filename:
            return "." + filename.rsplit(".", 1)[-1].lower()
        return ""
