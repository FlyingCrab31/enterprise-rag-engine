"""Shared alphanumeric tokenizer for BM25 indexing and querying."""

from __future__ import annotations

import re


def tokenize(text: str) -> list[str]:
    """Lowercase alphanumeric tokenization for sparse retrieval."""
    return re.findall(r"[a-z0-9]+", text.lower())
