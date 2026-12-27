"""Parse document policy headers, compute content hashes, and compare versions."""

from __future__ import annotations

import hashlib
import re
from datetime import datetime, timezone


def _extract_header(text: str, name: str) -> str | None:
    match = re.search(rf"^{name}:\s*(.+)$", text, re.MULTILINE | re.IGNORECASE)
    return match.group(1).strip() if match else None


def parse_policy_headers(text: str, slug: str) -> dict[str, str]:
    """Extract POLICY_ID, POLICY_VERSION, EFFECTIVE_DATE, and STATUS from markdown."""
    return {
        "policy_id": _extract_header(text, "POLICY_ID") or slug,
        "policy_version": _extract_header(text, "POLICY_VERSION") or "1.0",
        "effective_date": _extract_header(text, "EFFECTIVE_DATE") or "",
        "status": (_extract_header(text, "STATUS") or "active").lower(),
    }


def content_hash(text: str) -> str:
    """Return a short SHA-256 digest of document text."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def indexed_at_iso() -> str:
    """Return current UTC timestamp in ISO-8601 format."""
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def version_key(version: str) -> tuple[int, ...]:
    """Convert a version string like '2026.2' into a comparable integer tuple."""
    parts = re.split(r"[.\-_]", version.strip())
    nums = [int(re.sub(r"\D", "", p) or "0") for p in parts if p]
    return tuple(nums) if nums else (0,)


def compare_versions(a: str, b: str) -> int:
    """Return 1 if a > b, -1 if a < b, 0 if equal."""
    ka, kb = version_key(a), version_key(b)
    if ka == kb:
        return 0
    return 1 if ka > kb else -1
