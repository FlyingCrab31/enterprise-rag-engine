"""Ingest markdown corpus, split into chunks, and write chunks.jsonl + version_manifest.json."""

from __future__ import annotations

import argparse
import json

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter

from config import CHUNK_OVERLAP, CHUNK_SIZE, CHUNKS_PATH, CORPUS_DIR, VERSION_MANIFEST_PATH
from document_metadata import content_hash, indexed_at_iso, parse_policy_headers
from retrieval_policy import parse_document_audience
from version_policy import build_version_manifest, clear_version_cache


def load_corpus_documents() -> list[Document]:
    """Read all markdown files from CORPUS_DIR and attach policy/RBAC metadata."""
    docs: list[Document] = []
    timestamp = indexed_at_iso()
    for path in sorted(CORPUS_DIR.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        slug = path.stem
        audience = parse_document_audience(text, slug)
        policy = parse_policy_headers(text, slug)
        meta: dict[str, str] = {
            "source": slug,
            "path": path.name,
            "roles": ",".join(audience),
            "policy_id": policy["policy_id"],
            "policy_version": policy["policy_version"],
            "effective_date": policy["effective_date"],
            "status": policy["status"],
            "content_hash": content_hash(text),
            "indexed_at": timestamp,
        }
        if audience == ["security_lead"] or "SENSITIVITY: RESTRICTED" in text:
            meta["sensitivity"] = "restricted"
        docs.append(Document(page_content=text, metadata=meta))
    return docs


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest markdown corpus into data/chunks.jsonl")
    parser.add_argument("--rebuild", action="store_true", help="Overwrite existing chunks and manifest")
    args = parser.parse_args()

    if CHUNKS_PATH.is_file() and not args.rebuild:
        print(f"Chunks already exist: {CHUNKS_PATH} (pass --rebuild to overwrite)")
        return

    raw_docs = load_corpus_documents()
    if not raw_docs:
        raise SystemExit(f"No markdown files found in {CORPUS_DIR}")

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        separators=["\n\n", "\n", " ", ""],
    )
    chunks = splitter.split_documents(raw_docs)
    CHUNKS_PATH.parent.mkdir(parents=True, exist_ok=True)

    metas: list[dict] = []
    with CHUNKS_PATH.open("w", encoding="utf-8") as f:
        for idx, doc in enumerate(chunks):
            pid = doc.metadata.get("policy_id", doc.metadata.get("source", "doc"))
            pver = doc.metadata.get("policy_version", "1.0")
            row = {
                "id": f"{pid}@{pver}::{idx}",
                "text": doc.page_content,
                "metadata": doc.metadata,
            }
            metas.append(doc.metadata)
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    manifest = build_version_manifest(metas)
    VERSION_MANIFEST_PATH.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    clear_version_cache()

    print(f"Wrote {len(chunks)} chunks from {len(raw_docs)} documents -> {CHUNKS_PATH}")
    print(f"Wrote version manifest -> {VERSION_MANIFEST_PATH}")
    if manifest.get("latest_by_policy_id"):
        print("Latest versions:", manifest["latest_by_policy_id"])


if __name__ == "__main__":
    main()
