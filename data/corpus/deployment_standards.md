AUDIENCE: engineer | security_lead
POLICY_ID: deployment_standards
POLICY_VERSION: 2026.1
EFFECTIVE_DATE: 2026-01-15
STATUS: active

# Kinetix Systems — Production Deployment Standards

## Canary Rollouts
- Every production service change must roll out to a **5% canary** cohort for at least **20 minutes** before promoting to 100% traffic.
- Automated rollback triggers immediately if HTTP 5xx error rate exceeds **1.0%** or p99 latency increases by more than **25%** over baseline.

## Release Freeze Windows
- Standard production deploys are frozen every **Friday after 15:00 UTC** through **Monday 08:00 UTC**, unless approved by a VP of Engineering or Incident Commander for an active hotfix.
- End-of-quarter freeze applies during the final **3 business days** of each fiscal quarter.

## Approval Gates
- All database schema migrations require **2 peer approvals**, including at least one Staff Engineer or Database Reliability Engineer.
