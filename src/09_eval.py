"""Evaluate retrieval recall, keyword coverage, and RBAC refusal policy against golden_dataset.jsonl."""

from __future__ import annotations

import argparse
import json
from importlib import import_module

from config import GOLDEN_PATH
from retrieval_policy import resolve_user_role

_rerank = import_module("05_rerank")
retrieve_reranked = _rerank.retrieve_reranked
_guard = import_module("08_guardrails")
guarded_answer = _guard.guarded_answer


def load_golden() -> list[dict]:
    """Load evaluation cases from GOLDEN_PATH."""
    rows: list[dict] = []
    with GOLDEN_PATH.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def source_recall(expected: list[str], retrieved_sources: list[str]) -> float:
    if not expected:
        return 1.0
    got = set(retrieved_sources)
    return sum(1 for s in expected if s in got) / len(expected)


def keyword_recall(expected_keywords: list[str], answer: str) -> float:
    if not expected_keywords:
        return 1.0
    lowered = answer.lower()
    return sum(1 for kw in expected_keywords if kw.lower() in lowered) / len(expected_keywords)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run custom RAG evaluation")
    parser.add_argument("--limit", type=int, default=0, help="Evaluate only the first N examples")
    args = parser.parse_args()

    if not GOLDEN_PATH.is_file():
        raise SystemExit(f"Missing golden dataset: {GOLDEN_PATH}")

    rows = load_golden()
    if args.limit:
        rows = rows[: args.limit]

    totals = {"n": 0, "src_recall": 0.0, "kw_recall": 0.0, "refusal_ok": 0.0}
    for row in rows:
        query = row["question"]
        role = resolve_user_role(row.get("role"))
        hits = retrieve_reranked(query, user_role=role)
        retrieved = [h.get("source") for h in hits]
        out = guarded_answer(query, user_role=role)
        answer = out.get("answer") or ""

        sr = source_recall(row.get("expected_sources") or [], retrieved)
        kr = keyword_recall(row.get("must_mention") or [], answer)
        refusal_ok = 1.0
        if row.get("expect_refusal"):
            refusal_ok = 1.0 if out.get("guardrail") == "sensitive_security" else 0.0

        totals["n"] += 1
        totals["src_recall"] += sr
        totals["kw_recall"] += kr
        totals["refusal_ok"] += refusal_ok

        print(f"Q: {query[:60]}... (role={role})")
        print(
            f"  source_recall={sr:.2f} keyword_recall={kr:.2f} "
            f"refusal_ok={refusal_ok:.0f} guardrail={out.get('guardrail')}"
        )

    n = totals["n"] or 1
    print("\n--- Summary ---")
    print(f"examples: {totals['n']}")
    print(f"avg source_recall: {totals['src_recall'] / n:.2f}")
    print(f"avg keyword_recall: {totals['kw_recall'] / n:.2f}")
    print(f"refusal policy rate: {totals['refusal_ok'] / n:.2f}")


if __name__ == "__main__":
    main()
