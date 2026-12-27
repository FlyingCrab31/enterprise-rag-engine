# Enterprise RAG Engine — Hybrid Retrieval, RBAC & Policy Versioning

A production-oriented **Retrieval-Augmented Generation (RAG)** system built for internal engineering, operations, and security knowledge bases. Designed to solve four common failure modes of naive RAG in real-world deployments:

1. **Vocabulary Mismatch:** Combines **FAISS dense semantic search** with **BM25 sparse keyword retrieval** via **Reciprocal Rank Fusion (RRF)**, followed by **Cross-Encoder reranking**.
2. **Stale Policy Hallucinations:** Enforces deterministic **policy version & status filtering** (`active` vs. `superseded`) at retrieval time using a generated `version_manifest.json`.
3. **Unauthorized Data Leakage:** Applies **Role-Based Access Control (RBAC)** and **pre-generation security guardrails** *before* rank fusion and LLM invocation—preventing restricted documents from ever entering prompt context.
4. **Uncited / Unverified Answers:** Enforces strict inline `[source: <slug>]` citations, runs automated **zero-LLM citation grounding checks**, and evaluates quality with both deterministic regression metrics and **Ragas** LLM-as-judge scoring.

---

## System Architecture

```mermaid
flowchart LR
    A["Markdown Corpus<br/>(AUDIENCE + POLICY_VERSION)"] --> B["01_ingest.py<br/>Chunking & Version Manifest"]
    B --> C["02_index_dense.py<br/>FAISS Vector Store"]
    B --> D["03_index_sparse.py<br/>BM25Okapi Index"]
    Q["User Query + Role"] --> E["04_hybrid_search.py<br/>Pre-Fusion RBAC & Version Filter + RRF"]
    C --> E
    D --> E
    E --> F["05_rerank.py<br/>Cross-Encoder Reranker"]
    F --> G["08_guardrails.py<br/>Policy & Confidence Gate"]
    G -->|Allowed| H["06_rag_answer.py<br/>Grounded LLM Generation"]
    G -->|Blocked| R["Deterministic Refusal"]
    H --> I["07_grounding_check.py<br/>Citation Verification"]
```

---

## Key Engineering Decisions (Interview Highlights)

| Design Choice | Why It Matters |
|---|---|
| **Pre-Fusion RBAC + Over-Fetching (`DENSE_FETCH_K`)** | Filtering *after* top-k retrieval starves the context window when restricted chunks rank high. Over-fetching (`DENSE_FETCH_K=60`) and filtering before RRF guarantees `top_k` authorized candidates without leaking restricted text. |
| **Hybrid Search (FAISS + BM25) with RRF** | Dense embeddings capture semantic intent ("acknowledge a critical outage"), while BM25 catches exact identifiers (`SEV-1`, `FINDING-2026-01`, `SOC 2`). RRF merges both rank lists without brittle score calibration. |
| **Cross-Encoder Reranking (`ms-marco-MiniLM-L-6-v2`)** | Bi-encoders embed query and chunk independently; a cross-encoder scores `[query, chunk]` pairs jointly, sharpening precision on the final `RERANK_TOP_K=4` chunks and enabling a `MIN_RERANK_SCORE` confidence gate. |
| **Deterministic Policy Versioning** | Documents declare `POLICY_ID`, `POLICY_VERSION`, and `STATUS`. At retrieval time, `version_policy.py` automatically drops `superseded` and non-latest versions (e.g., `2025.1` 60-min SLA is excluded in favor of `2026.2` 15-min SLA). |
| **Two-Layer Evaluation (`09_eval.py` + `10_eval_ragas.py`)** | Fast deterministic checks measure `source_recall`, `keyword_recall`, and RBAC refusal accuracy on every change; Ragas measures `faithfulness`, `answer_relevancy`, `context_precision`, and `context_recall`. |

---

## Observed Evaluation Results

Evaluated across 16 golden test cases in `data/golden_dataset.jsonl` (12 standard engineering queries, 3 restricted `security_lead` queries, and 1 unauthorized `engineer` refusal check):

| Metric | Score | Notes |
|---|---|---|
| **Source Recall** | **1.00** | Expected policy document retrieved in top-k for 100% of queries |
| **Keyword Recall** | **0.91** | Ground-truth facts & SLAs present in generated answers |
| **RBAC Refusal Policy Rate** | **1.00** | Restricted queries blocked for `engineer` and answered for `security_lead` |

---

## Project Structure

```text
├── data/
│   ├── corpus/                  # 9 versioned Markdown policy documents (active, superseded, restricted)
│   └── golden_dataset.jsonl     # 16-case evaluation suite (public, restricted, and refusal cases)
├── src/
│   ├── 01_ingest.py             # Chunking, content hashing, version_manifest.json
│   ├── 02_index_dense.py        # FAISS index (OpenRouter/OpenAI or local all-MiniLM-L6-v2)
│   ├── 03_index_sparse.py       # BM25Okapi sparse index
│   ├── 04_hybrid_search.py      # Pre-fusion RBAC/version filter + RRF
│   ├── 05_rerank.py             # Cross-encoder reranking
│   ├── 06_rag_answer.py         # Grounded LLM generation with inline citations
│   ├── 07_grounding_check.py    # Zero-LLM citation verification
│   ├── 08_guardrails.py         # Role-based access & confidence guardrails
│   ├── 09_eval.py               # Deterministic recall & refusal evaluation
│   ├── 10_eval_ragas.py         # Ragas LLM-as-judge evaluation
│   ├── retrieval_policy.py      # RBAC & sensitive-query detection
│   ├── version_policy.py        # Policy version & superseded filtering
│   ├── document_metadata.py     # Header parsing, SHA-256 hashing, semver comparison
│   └── run_pipeline.py          # One-shot end-to-end runner
├── env.example
└── requirements.txt
```

---

## Quickstart

### 1. Environment Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cp env.example .env
# Set GROQ_API_KEY or OPENROUTER_API_KEY in .env
```

> Embeddings default to the local `sentence-transformers/all-MiniLM-L6-v2` model when no API embedding key is set.

### 2. Build Indexes & Run End-to-End

```bash
cd src
python run_pipeline.py --role engineer "What is the SEV-1 acknowledgement SLA?" --rebuild
```

### 3. Step-by-Step Pipeline & RBAC Demo

```bash
cd src

# Rebuild indexes individually
python 01_ingest.py --rebuild
python 02_index_dense.py --rebuild
python 03_index_sparse.py --rebuild

# Inspect retrieval, reranking, grounding, and guardrails
python 04_hybrid_search.py --role engineer "What is the SEV-1 acknowledgement SLA?"
python 05_rerank.py --role engineer "What is the SEV-1 acknowledgement SLA?"
python 07_grounding_check.py --role engineer "What is the SEV-1 acknowledgement SLA?"

# RBAC enforcement: blocked for engineer, allowed for security_lead
python 08_guardrails.py --role engineer "What were the Q1 2026 penetration test findings?"
python 08_guardrails.py --role security_lead "What was the CVSS score for FINDING-2026-01?"
```

### 4. Run Evaluations

```bash
cd src
python 09_eval.py
python 10_eval_ragas.py --limit 5
```
