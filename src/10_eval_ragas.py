"""Ragas LLM-as-judge evaluation on data/golden_dataset.jsonl."""

from __future__ import annotations

import argparse
import json
from importlib import import_module

import nest_asyncio
from datasets import Dataset
from ragas import evaluate
from ragas.metrics import (
    answer_relevancy,
    context_precision,
    context_recall,
    faithfulness,
)

from config import GOLDEN_PATH
from ragas_setup import get_ragas_embeddings, get_ragas_llm
from retrieval_policy import resolve_user_role

nest_asyncio.apply()

_rerank = import_module("05_rerank")
retrieve_reranked = _rerank.retrieve_reranked
_rag = import_module("06_rag_answer")
answer_query = _rag.answer_query


def load_golden() -> list[dict]:
    rows: list[dict] = []
    with GOLDEN_PATH.open(encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def build_eval_rows(rows: list[dict], limit: int = 0) -> list[dict]:
    """Generate RAG answers and contexts for non-refusal golden examples."""
    selected = rows[:limit] if limit else rows
    eval_rows: list[dict] = []
    skipped = 0

    for row in selected:
        if row.get("expect_refusal"):
            skipped += 1
            continue
        gt = (row.get("ground_truth") or "").strip()
        if not gt:
            skipped += 1
            continue
        query = row["question"]
        role = resolve_user_role(row.get("role"))
        hits = retrieve_reranked(query, user_role=role)
        contexts = [h.get("text") or "" for h in hits if h.get("text")]
        if not contexts:
            print(f"skip (no contexts): {query[:50]}...")
            skipped += 1
            continue
        gen = answer_query(query, user_role=role)
        eval_rows.append(
            {
                "question": query,
                "answer": (gen.get("answer") or "").strip(),
                "contexts": contexts,
                "ground_truth": gt,
                "role": role,
            }
        )
    print(f"Ragas eval rows: {len(eval_rows)} (skipped {skipped})")
    return eval_rows


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Ragas metrics on golden_dataset.jsonl")
    parser.add_argument("--limit", type=int, default=0, help="Max golden rows to evaluate")
    parser.add_argument(
        "--metrics",
        type=str,
        default="faithfulness,answer_relevancy,context_precision,context_recall",
        help="Comma-separated Ragas metric names",
    )
    args = parser.parse_args()

    if not GOLDEN_PATH.is_file():
        raise SystemExit(f"Missing golden dataset: {GOLDEN_PATH}")

    metric_registry = {
        "faithfulness": faithfulness,
        "answer_relevancy": answer_relevancy,
        "context_precision": context_precision,
        "context_recall": context_recall,
    }
    metrics = [
        metric_registry[name.strip().lower()]
        for name in args.metrics.split(",")
        if name.strip().lower() in metric_registry
    ]
    if not metrics:
        raise SystemExit("No valid Ragas metrics selected")

    rows = build_eval_rows(load_golden(), limit=args.limit)
    if not rows:
        raise SystemExit("No evaluation rows built (check indexes and ground_truth fields)")

    dataset = Dataset.from_dict(
        {
            "question": [r["question"] for r in rows],
            "answer": [r["answer"] for r in rows],
            "contexts": [r["contexts"] for r in rows],
            "ground_truth": [r["ground_truth"] for r in rows],
        }
    )

    print(f"Running Ragas on {len(rows)} examples with metrics: {[m.name for m in metrics]}")
    result = evaluate(
        dataset=dataset,
        metrics=metrics,
        llm=get_ragas_llm(),
        embeddings=get_ragas_embeddings(),
    )

    print("\n--- Ragas Summary (0-1, higher is better) ---")
    print(result)
    try:
        df = result.to_pandas()
        print("\n--- Per-Metric Means ---")
        print(df.mean(numeric_only=True))
    except Exception:
        pass


if __name__ == "__main__":
    main()
