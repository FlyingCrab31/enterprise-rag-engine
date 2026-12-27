"""Pre-generation RBAC and retrieval-quality guardrails."""

from __future__ import annotations

import argparse
from importlib import import_module
from typing import Any

from cli_roles import add_role_argument, role_from_args
from config import MIN_RERANK_SCORE, RERANK_TOP_K
from retrieval_policy import REFUSAL_SENSITIVE, resolve_user_role, sensitive_query_blocked

_rerank = import_module("05_rerank")
retrieve_reranked = _rerank.retrieve_reranked
_rag = import_module("06_rag_answer")
generate_from_hits = _rag.generate_from_hits

REFUSAL_LOW_CONFIDENCE = "I could not find reliable context for that question in the indexed corpus."


def apply_retrieval_guardrails(query: str, user_role: str | None = None) -> dict[str, Any]:
    """Validate access policy and rerank quality before invoking the LLM."""
    role = resolve_user_role(user_role)
    hits = retrieve_reranked(query, user_role=role)
    if sensitive_query_blocked(query, role, hits):
        return {"allowed": False, "reason": "sensitive_security", "hits": []}
    if not hits:
        return {"allowed": False, "reason": "empty_retrieval", "hits": []}
    if hits[0].get("rerank_score", 0.0) < MIN_RERANK_SCORE:
        return {"allowed": False, "reason": "low_rerank_score", "hits": hits[:3]}
    return {"allowed": True, "reason": "ok", "hits": hits[:RERANK_TOP_K]}


def guarded_answer(query: str, user_role: str | None = None) -> dict[str, Any]:
    """Run guardrails and generate an answer only if policy and quality checks pass."""
    check = apply_retrieval_guardrails(query, user_role=user_role)
    if not check["allowed"]:
        refusal = (
            REFUSAL_SENSITIVE
            if check["reason"] == "sensitive_security"
            else REFUSAL_LOW_CONFIDENCE
        )
        return {
            "answer": refusal,
            "sources": [],
            "guardrail": check["reason"],
            "contexts": check.get("hits") or [],
        }

    result = generate_from_hits(query, check["hits"])
    result["guardrail"] = "ok"
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Run guarded RAG pipeline")
    parser.add_argument("query", type=str)
    add_role_argument(parser)
    args = parser.parse_args()

    role = role_from_args(args)
    print(f"user_role={role}")
    out = guarded_answer(args.query, user_role=role)
    print("guardrail:", out.get("guardrail"))
    print("sources:", out.get("sources"))
    print("\n" + out["answer"])


if __name__ == "__main__":
    main()
