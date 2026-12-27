AUDIENCE: security_lead
SENSITIVITY: RESTRICTED
POLICY_ID: security_audit_findings
POLICY_VERSION: 2026.1
EFFECTIVE_DATE: 2026-03-10
STATUS: active

# Kinetix Systems — Confidential Q1 2026 Penetration Test & Audit Findings

> **Classification:** RESTRICTED — Security Leadership & Admin Only. Do not distribute to general engineering channels.

## Critical & High Findings
- **FINDING-2026-01 (High — CVSS 8.1):** Internal token-exchange microservice (`auth-bridge`) accepted expired JWT refresh tokens within a 12-minute clock-skew window. Remediation owner: **Maya Chen** (Target patch: 2026-04-05).
- **FINDING-2026-02 (Medium — CVSS 6.4):** Staging object-storage proxy allowed SSRF against internal metadata endpoints when custom headers were forwarded. Remediation owner: **Devon Patel**.

## Bug Bounty & Audit Payouts
- Total Q1 2026 private bug bounty payouts reached **$42,500 USD** across 7 validated reports.
- Largest single bounty award was **$15,000 USD** for the `auth-bridge` token-exchange vulnerability.
- External pen-test vendor engagement fee for Q1 2026 was **$68,000 USD** (Aegis Red Team).
