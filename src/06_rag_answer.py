"""Generate a grounded, cited answer from reranked retrieval hits."""

from __future__ import annotations

import argparse
from importlib import import_module
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage

from cli_roles import add_role_argument, role_from_args
from config import get_llm

_rerank = import_module("05_rerank")
retrieve_reranked = _rerank.retrieve_reranked

SYSTEM_PROMPT = """You are a precise engineering and security policy assistant for Kinetix Systems.
Answer ONLY using the provided context blocks. If the context does not contain the answer, state that you do not know.
Cite sources inline as [source: <slug>] matching the context headers.
Never fabricate policies, metrics, names, or URLs."""


def build_context(hits: list[dict[str, Any]]) -> str:
    """Format retrieved chunks into numbered context blocks with source headers."""
    blocks: list[str] = []
    for i, hit in enumerate(hits, start=1):
        slug = hit.get("source", f"chunk{i}")
        meta = hit.get("metadata") or {}
        version = meta.get("policy_version")
        header = f"### Context {i} [source: {slug}"
        if version:
            header += f" | policy_version: {version}"
        header += "]\n"
        blocks.append(header + hit["text"])
    return "\n\n".join(blocks)


def generate_from_hits(query: str, hits: list[dict[str, Any]]) -> dict[str, Any]:
    """Invoke the LLM on pre-retrieved hits and return answer + source slugs."""
    context = build_context(hits)
    llm = get_llm()
    response = llm.invoke(
        [
            SystemMessage(content=SYSTEM_PROMPT),
            HumanMessage(content=f"Question:\n{query}\n\nContext:\n{context}"),
        ]
    )
    sources = sorted({h["source"] for h in hits if h.get("source")})
    return {
        "answer": response.content,
        "sources": sources,
        "contexts": hits,
    }


def answer_query(query: str, user_role: str | None = None) -> dict[str, Any]:
    """Retrieve reranked hits and generate a grounded answer."""
    hits = retrieve_reranked(query, user_role=user_role)
    if not hits:
        return {"answer": "No retrieved context. Refusing to guess.", "sources": [], "contexts": []}
    return generate_from_hits(query, hits)


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate a grounded RAG answer")
    parser.add_argument("query", type=str)
    add_role_argument(parser)
    args = parser.parse_args()

    role = role_from_args(args)
    print(f"user_role={role}")
    result = answer_query(args.query, user_role=role)
    print("Sources:", ", ".join(result["sources"]))
    print("\n" + result["answer"])


if __name__ == "__main__":
    main()
