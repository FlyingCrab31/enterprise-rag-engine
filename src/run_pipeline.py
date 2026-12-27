"""One-shot runner: ingest -> build indexes -> guarded RAG answer."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

SRC_DIR = Path(__file__).resolve().parent


def run_step(script: str, extra: list[str] | None = None) -> None:
    cmd = [sys.executable, str(SRC_DIR / script)] + (extra or [])
    print("$", " ".join(cmd))
    subprocess.check_call(cmd, cwd=str(SRC_DIR))


def main() -> None:
    parser = argparse.ArgumentParser(description="Run end-to-end RAG pipeline")
    parser.add_argument("query", nargs="?", default="What is the SEV-1 acknowledgement SLA?")
    parser.add_argument("--rebuild", action="store_true", help="Rebuild chunks and indexes")
    parser.add_argument("--skip-index", action="store_true", help="Skip ingest and index steps")
    parser.add_argument("--role", type=str, default=None, help="engineer | security_lead | admin")
    args = parser.parse_args()

    rebuild_flag = ["--rebuild"] if args.rebuild else []
    if not args.skip_index:
        run_step("01_ingest.py", rebuild_flag)
        run_step("02_index_dense.py", rebuild_flag)
        run_step("03_index_sparse.py", rebuild_flag)

    query_args = ["--role", args.role, args.query] if args.role else [args.query]
    run_step("08_guardrails.py", query_args)


if __name__ == "__main__":
    main()
