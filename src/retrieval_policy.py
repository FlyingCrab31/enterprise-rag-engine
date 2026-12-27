"""Role-based access control (RBAC) and sensitive-query guardrails."""

from __future__ import annotations

import os
import re
from typing import Any

from config import SENSITIVE_SOURCE_SLUGS, env_flag
from version_policy import payload_version_allowed

REFUSAL_SENSITIVE = (
    "Access denied: restricted penetration test findings, vulnerability details, "
    "and bug bounty payouts are limited to Security Leadership. "
    "Please consult public engineering policies or contact the Security team."
)

REFUSAL_ROLE = "Your role does not have permission to access the documents required for this query."

_SENSITIVE_TOPIC = re.compile(
    r"\b(penetration\s+test|pen-?test|bug\s+bounty|bounty|payout|cve|cvss|zero-?day|audit\s+finding|ssrf|auth-bridge|finding-2026)\b",
    re.IGNORECASE,
)

_SENSITIVE_ENTITY = re.compile(
    r"\b(aegis|maya\s+chen|devon\s+patel|remediation\s+owner|vulnerability|vulnerabilities|exploit)\b",
    re.IGNORECASE,
)

_VALID_ROLES = frozenset({"engineer", "security_lead", "admin"})


def allow_sensitive_retrieval() -> bool:
    """Bypass RBAC filtering when explicitly enabled for testing."""
    return env_flag("ALLOW_SENSITIVE_RETRIEVAL", "false")


def resolve_user_role(role: str | None = None) -> str:
    """Normalize and validate the caller's role ('admin' maps to 'security_lead')."""
    raw = (role or os.getenv("USER_ROLE", "engineer")).strip().lower()
    if raw not in _VALID_ROLES:
        raise ValueError(f"Unknown role {raw!r}; expected engineer | security_lead | admin")
    return "security_lead" if raw == "admin" else raw


def roles_from_meta(meta: dict[str, Any]) -> list[str]:
    """Determine allowed roles for a chunk from its metadata."""
    raw_roles = meta.get("roles")
    if isinstance(raw_roles, list):
        return [str(r).strip().lower() for r in raw_roles if str(r).strip()]
    if isinstance(raw_roles, str) and raw_roles.strip():
        return [r.strip().lower() for r in raw_roles.split(",") if r.strip()]
    source = (meta.get("source") or "").strip()
    if meta.get("sensitivity") == "restricted" or source in SENSITIVE_SOURCE_SLUGS:
        return ["security_lead"]
    return ["engineer", "security_lead"]


def hit_accessible(hit: dict[str, Any], user_role: str) -> bool:
    """Check whether the user's role is permitted to view a retrieved hit."""
    if allow_sensitive_retrieval():
        return True
    role = resolve_user_role(user_role)
    meta = hit.get("metadata") or {}
    if not meta and hit.get("source"):
        meta = {"source": hit["source"]}
    return role in roles_from_meta(meta)


def payload_accessible(payload: dict[str, Any], user_role: str) -> bool:
    """Verify both policy version eligibility and role-based access for a chunk."""
    meta = payload.get("metadata") or {}
    if not payload_version_allowed(meta):
        return False
    return hit_accessible({"metadata": meta, "source": meta.get("source")}, user_role)


def is_sensitive_security_query(query: str) -> bool:
    """Detect queries targeting restricted audit findings, CVEs, or bounty payouts."""
    q = query.strip()
    if not q:
        return False
    if _SENSITIVE_TOPIC.search(q):
        return True
    return bool(_SENSITIVE_ENTITY.search(q))


def sensitive_query_blocked(query: str, user_role: str, hits_after_filter: list[dict[str, Any]]) -> bool:
    """Return True if a sensitive security query must be refused for this role."""
    if not is_sensitive_security_query(query) or allow_sensitive_retrieval():
        return False
    role = resolve_user_role(user_role)
    if role == "security_lead":
        return len(hits_after_filter) == 0
    return True


def parse_document_audience(text: str, slug: str) -> list[str]:
    """Parse AUDIENCE header from markdown, defaulting to restricted if marked."""
    match = re.search(r"^AUDIENCE:\s*(.+)$", text, re.MULTILINE | re.IGNORECASE)
    if match:
        parts = [p.strip().lower().replace(" ", "_") for p in match.group(1).split("|")]
        return [p for p in parts if p in _VALID_ROLES]
    if "SENSITIVITY: RESTRICTED" in text or slug in SENSITIVE_SOURCE_SLUGS:
        return ["security_lead"]
    return ["engineer", "security_lead"]
