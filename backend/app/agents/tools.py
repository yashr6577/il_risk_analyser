"""
Custom ADK tool for risk report analysis.

Implements the `analyze_risk_report` tool that the RiskAnalysisAgent
invokes to generate structured underwriting risk assessments.
"""

from __future__ import annotations

import logging
import re
from collections import Counter
from math import log

logger = logging.getLogger(__name__)


def analyze_risk_report(report_text: str) -> dict:
    """
    Analyze a risk report and return structured analysis data.

    This tool is invoked by the RiskAnalysisAgent during the initial
    report analysis phase. It preprocesses the report text and returns
    a structured payload that guides the agent's analysis output.

    Args:
        report_text: The full extracted text of the risk report.

    Returns:
        Dictionary containing analysis metadata and preprocessed content.
    """
    logger.info("analyze_risk_report tool invoked, text length: %d", len(report_text))

    # Extract key sections from the report
    sections = _extract_sections(report_text)

    # Identify potential risk keywords
    risk_indicators = _identify_risk_indicators(report_text)

    # Calculate basic text statistics
    stats = _calculate_text_stats(report_text)

    result = {
        "report_text": report_text,
        "sections_found": sections,
        "risk_indicators": risk_indicators,
        "text_statistics": stats,
        "instruction": (
            "Using the provided report text, generate a comprehensive "
            "underwriting risk assessment following the structured format "
            "specified in your system instructions. Reference specific "
            "sections and paragraphs from the report."
        ),
    }

    logger.info(
        "analyze_risk_report completed: %d sections, %d risk indicators",
        len(sections), len(risk_indicators),
    )
    return result


def retrieve_relevant_chunks(
    query: str,
    chunks: list[str],
    top_k: int = 5,
) -> list[str]:
    """
    Retrieve the most relevant chunks for a given query using TF-IDF scoring.

    Implements a lightweight retrieval mechanism without external vector
    databases. Uses term frequency-inverse document frequency scoring
    to find chunks most relevant to the user's question.

    Args:
        query: User's question or search query.
        chunks: List of text chunks from the report.
        top_k: Number of top chunks to return.

    Returns:
        List of most relevant text chunks, ordered by relevance.
    """
    if not chunks or not query.strip():
        return chunks[:top_k] if chunks else []

    # Tokenize query
    query_tokens = _tokenize(query.lower())
    if not query_tokens:
        return chunks[:top_k]

    # Calculate IDF for each query token across all chunks
    num_chunks = len(chunks)
    idf_scores: dict[str, float] = {}
    for token in set(query_tokens):
        doc_count = sum(1 for chunk in chunks if token in chunk.lower())
        # Smoothed IDF
        idf_scores[token] = log((num_chunks + 1) / (doc_count + 1)) + 1

    # Score each chunk
    chunk_scores: list[tuple[int, float]] = []
    for idx, chunk in enumerate(chunks):
        chunk_lower = chunk.lower()
        chunk_tokens = _tokenize(chunk_lower)
        if not chunk_tokens:
            chunk_scores.append((idx, 0.0))
            continue

        # Term frequency in this chunk
        tf = Counter(chunk_tokens)
        max_tf = max(tf.values()) if tf else 1

        # TF-IDF score for this chunk against the query
        score = 0.0
        for token in query_tokens:
            if token in tf:
                # Normalized TF * IDF
                normalized_tf = tf[token] / max_tf
                score += normalized_tf * idf_scores.get(token, 1.0)

        # Boost for exact phrase matches
        if query.lower() in chunk_lower:
            score *= 2.0

        # Boost for multiple query term co-occurrence
        matched_terms = sum(1 for t in set(query_tokens) if t in chunk_lower)
        if matched_terms > 1:
            score *= (1.0 + 0.3 * matched_terms)

        chunk_scores.append((idx, score))

    # Sort by score descending and return top-k chunks
    chunk_scores.sort(key=lambda x: x[1], reverse=True)
    top_indices = [idx for idx, score in chunk_scores[:top_k] if score > 0]

    # If no meaningful matches, return first chunks as fallback
    if not top_indices:
        top_indices = list(range(min(top_k, num_chunks)))

    relevant = [chunks[i] for i in top_indices]
    logger.info(
        "Retrieved %d relevant chunks for query (top scores: %s)",
        len(relevant),
        [f"{s:.2f}" for _, s in chunk_scores[:top_k]],
    )
    return relevant


# ── Private Helpers ──────────────────────────────────────────────────────────

def _tokenize(text: str) -> list[str]:
    """Split text into lowercase tokens, removing stopwords and short tokens."""
    # Simple tokenization: split on non-alphanumeric characters
    tokens = re.findall(r'\b[a-z]{2,}\b', text.lower())

    # Remove common English stopwords
    stopwords = {
        "the", "is", "at", "which", "on", "a", "an", "and", "or", "but",
        "in", "with", "to", "for", "of", "not", "no", "can", "had", "have",
        "was", "were", "are", "been", "be", "do", "does", "did", "will",
        "would", "could", "should", "may", "might", "shall", "this", "that",
        "these", "those", "it", "its", "from", "by", "as", "into", "through",
        "during", "before", "after", "above", "below", "between", "each",
        "few", "more", "most", "other", "some", "such", "than", "too",
        "very", "just", "about", "also", "then", "so", "if", "when",
        "what", "how", "where", "who", "why", "all", "any", "both",
    }
    return [t for t in tokens if t not in stopwords]


def _extract_sections(text: str) -> list[str]:
    """Extract section headings from the report text."""
    # Look for common section patterns
    patterns = [
        r'^#{1,3}\s+(.+)$',                    # Markdown headings
        r'^([A-Z][A-Z\s]{3,})\s*$',            # ALL CAPS lines
        r'^\d+\.\s+([A-Z].+)$',                # Numbered sections
        r'^(?:Section|Chapter|Part)\s+\d+[:\s]+(.+)$',  # Named sections
    ]

    sections = []
    for line in text.split('\n'):
        line = line.strip()
        if not line:
            continue
        for pattern in patterns:
            match = re.match(pattern, line, re.MULTILINE)
            if match:
                sections.append(match.group(1).strip())
                break

    return sections[:20]  # Limit to prevent bloat


def _identify_risk_indicators(text: str) -> list[str]:
    """Identify risk-related keywords and phrases in the text."""
    risk_keywords = [
        "risk", "hazard", "danger", "damage", "loss", "fire", "flood",
        "earthquake", "theft", "liability", "exposure", "claim",
        "accident", "injury", "fatality", "defect", "violation",
        "non-compliance", "deterioration", "erosion", "structural",
        "electrical", "plumbing", "roof", "foundation", "mold",
        "asbestos", "contamination", "pollution", "subsidence",
        "collision", "total loss", "fraud", "arson", "vandalism",
        "negligence", "breach", "inadequate", "insufficient",
        "expired", "overdue", "critical", "severe", "major", "minor",
    ]

    text_lower = text.lower()
    found = []
    for keyword in risk_keywords:
        count = text_lower.count(keyword)
        if count > 0:
            found.append(f"{keyword} ({count} occurrences)")

    return sorted(found, key=lambda x: int(re.search(r'\((\d+)', x).group(1)), reverse=True)[:15]


def _calculate_text_stats(text: str) -> dict:
    """Calculate basic text statistics."""
    words = text.split()
    sentences = re.split(r'[.!?]+', text)
    paragraphs = [p.strip() for p in text.split('\n\n') if p.strip()]

    return {
        "total_characters": len(text),
        "total_words": len(words),
        "total_sentences": len([s for s in sentences if s.strip()]),
        "total_paragraphs": len(paragraphs),
        "avg_words_per_sentence": round(
            len(words) / max(len(sentences), 1), 1
        ),
    }
