AUDIENCE: engineer | security_lead
POLICY_ID: access_control
POLICY_VERSION: 2026.1
EFFECTIVE_DATE: 2026-02-01
STATUS: active

# Kinetix Systems — Identity & Access Control Policy

## Authentication & Session Limits
- Hardware-backed **FIDO2 / WebAuthn MFA** is mandatory for all GitHub, AWS, and production Kubernetes access.
- Temporary production SSH/bastion certificates expire automatically after **4 hours** and require a linked Jira or incident ticket.

## Least Privilege & Reviews
- Direct write access to production databases is prohibited outside break-glass emergency roles; break-glass sessions are logged and auto-expire in **60 minutes**.
- Engineering managers and security leads must complete **quarterly access reviews** within **10 business days** of quarter start.
