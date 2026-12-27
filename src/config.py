"""Shared paths, hyperparameters, and LLM/embedding client factories."""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
CORPUS_DIR = DATA_DIR / "corpus"
INDEX_DIR = DATA_DIR / "index"
CHUNKS_PATH = DATA_DIR / "chunks.jsonl"
VERSION_MANIFEST_PATH = DATA_DIR / "version_manifest.json"
GOLDEN_PATH = DATA_DIR / "golden_dataset.jsonl"
FAISS_DIR = INDEX_DIR / "faiss"
BM25_PATH = INDEX_DIR / "bm25.pkl"

load_dotenv(PROJECT_ROOT / ".env")

CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "800"))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "150"))
DENSE_TOP_K = int(os.getenv("DENSE_TOP_K", "12"))
SPARSE_TOP_K = int(os.getenv("SPARSE_TOP_K", "12"))
# Over-fetch dense candidates so post-retrieval role filtering still fills top-k.
DENSE_FETCH_K = int(os.getenv("DENSE_FETCH_K", str(max(DENSE_TOP_K * 5, 40))))
HYBRID_TOP_K = int(os.getenv("HYBRID_TOP_K", "8"))
RERANK_TOP_K = int(os.getenv("RERANK_TOP_K", "4"))
MIN_RERANK_SCORE = float(os.getenv("MIN_RERANK_SCORE", "-5.0"))

_DEFAULT_SENSITIVE = "restricted_zero_day_and_audit_findings"
SENSITIVE_SOURCE_SLUGS = frozenset(
    slug.strip()
    for slug in os.getenv("SENSITIVE_SOURCE_SLUGS", _DEFAULT_SENSITIVE).split(",")
    if slug.strip()
)

EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "openai/text-embedding-3-small")
CHAT_MODEL = os.getenv("CHAT_MODEL", "openrouter/free")


def env_flag(name: str, default: str = "false") -> bool:
    """Parse a boolean environment variable."""
    return os.getenv(name, default).strip().lower() in ("1", "true", "yes")


def get_embeddings():
    """Return an OpenRouter/OpenAI embedding client or fall back to local MiniLM."""
    api_key = (os.getenv("OPENROUTER_API_KEY") or os.getenv("OPENAI_API_KEY") or "").strip()
    if api_key:
        from langchain_openai import OpenAIEmbeddings

        return OpenAIEmbeddings(
            model=EMBEDDING_MODEL,
            api_key=api_key,
            base_url=os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1"),
        )
    from langchain_community.embeddings import HuggingFaceEmbeddings

    local_model = os.getenv("LOCAL_EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
    print(f"Using local embeddings: {local_model}")
    return HuggingFaceEmbeddings(model_name=local_model)


def get_llm():
    """Return a configured Groq or OpenRouter chat model."""
    groq_key = (os.getenv("GROQ_API_KEY") or "").strip()
    if groq_key:
        from langchain_groq import ChatGroq

        return ChatGroq(model="openai/gpt-oss-120b", temperature=0.2)

    openrouter_key = (os.getenv("OPENROUTER_API_KEY") or "").strip()
    if not openrouter_key:
        raise RuntimeError("Set GROQ_API_KEY or OPENROUTER_API_KEY in .env")

    from langchain_openai import ChatOpenAI

    return ChatOpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=openrouter_key,
        model=CHAT_MODEL,
        temperature=0.2,
    )
