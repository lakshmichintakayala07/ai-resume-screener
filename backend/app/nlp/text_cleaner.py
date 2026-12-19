"""
Text Preprocessing and Cleaning Module.
Provides NLP normalization, stopword filtering, tokenization, and contact regex helpers.
Designed to preserve meaningful technical tokens (e.g., c++, c#, scikit-learn, node.js, ci/cd).
"""

import re
from typing import List

BASIC_STOPWORDS = {
    "a", "about", "above", "after", "again", "against", "all", "am", "an", "and", "any",
    "are", "as", "at", "be", "because", "been", "before", "being", "below", "between",
    "both", "but", "by", "can", "cannot", "could", "did", "do", "does", "doing", "down",
    "during", "each", "few", "for", "from", "further", "had", "has", "have", "having",
    "he", "her", "here", "hers", "herself", "him", "himself", "his", "how", "i", "if",
    "in", "into", "is", "it", "its", "itself", "me", "more", "most", "my", "myself",
    "no", "nor", "not", "of", "off", "on", "once", "only", "or", "other", "our", "ours",
    "ourselves", "out", "over", "own", "same", "she", "should", "so", "some", "such",
    "than", "that", "the", "their", "theirs", "them", "themselves", "then", "there",
    "these", "they", "this", "those", "through", "to", "too", "under", "until", "up",
    "very", "was", "we", "were", "what", "when", "where", "which", "while", "who",
    "whom", "why", "with", "would", "you", "your", "yours", "yourself", "yourselves",
    "using", "used", "work", "worked", "working", "role", "sample", "demo",
}


def clean_text(text: str) -> str:
    """Lowercases text, collapses whitespace, and strips non-ASCII noise."""
    if not text:
        return ""
    text = text.lower()
    text = re.sub(r"[\r\n\t]+", " ", text)
    text = re.sub(r"[^\x00-\x7F]+", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def tokenize(text: str) -> List[str]:
    """Tokenizes text while keeping tech tokens like c++, c#, node.js, ci/cd, scikit-learn."""
    cleaned = clean_text(text)
    tokens = re.findall(r"[a-z0-9][a-z0-9+#./-]*[a-z0-9+#]|[a-z0-9+#]+", cleaned)
    return [t.strip(".,;:") for t in tokens if t.strip(".,;:")]


def preprocess_for_tfidf(text: str) -> str:
    """Normalizes text for TF-IDF vectorization by filtering stopwords and pure numbers."""
    tokens = tokenize(text)
    filtered = [
        t for t in tokens
        if t not in BASIC_STOPWORDS
        and not t.isdigit()
        and (len(t) > 1 or t in {"c", "r"})
    ]
    return " ".join(filtered)


def extract_email(text: str) -> str:
    """Extracts the first email address found in text."""
    pattern = r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}"
    match = re.search(pattern, text)
    return match.group(0) if match else ""


def extract_phone(text: str) -> str:
    """Extracts an Indian or international phone number (ignores bare years/dates)."""
    patterns = [
        r"(?:\+91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}\b",
        r"(?:\+91[\s-]?)?[6-9]\d{9}\b",
        r"\+\d{1,3}[\s.-]?\(?\d{2,4}\)?[\s.-]?\d{3,4}[\s.-]?\d{4}\b",
        r"\(?\d{3}\)?[\s.-]\d{3}[\s.-]\d{4}\b",
    ]
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            return match.group(0).strip()
    return ""


def extract_linkedin(text: str) -> str:
    """Extracts LinkedIn profile URL normalized with https://."""
    pattern = r"(?:https?://)?(?:www\.)?linkedin\.com/in/[a-zA-Z0-9_-]+/?"
    match = re.search(pattern, text, re.IGNORECASE)
    if not match:
        return ""
    url = match.group(0).rstrip("/")
    return url if url.lower().startswith("http") else f"https://{url}"


def extract_github(text: str) -> str:
    """Extracts GitHub profile URL normalized with https://."""
    pattern = r"(?:https?://)?(?:www\.)?github\.com/[a-zA-Z0-9_-]+/?"
    match = re.search(pattern, text, re.IGNORECASE)
    if not match:
        return ""
    url = match.group(0).rstrip("/")
    return url if url.lower().startswith("http") else f"https://{url}"
