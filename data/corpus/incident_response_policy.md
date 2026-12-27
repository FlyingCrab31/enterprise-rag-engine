AUDIENCE: engineer | security_lead
POLICY_ID: incident_response
POLICY_VERSION: 2026.2
EFFECTIVE_DATE: 2026-03-01
STATUS: active

# Kinetix Systems — Incident Response Policy (2026.2)

## Severity Levels & Response SLAs
- **SEV-1 (Critical Production Outage or Active Data Exposure):** Primary on-call engineer must acknowledge the page within **15 minutes**. Incident Commander (IC) must join the war room within **20 minutes**. Customer status page updates are required every **30 minutes**.
- **SEV-2 (Major Degradation):** Primary on-call must acknowledge within **30 minutes**. Status updates every **60 minutes**.
- **SEV-3 (Minor / Single-Tenant Bug):** Triaged within **1 business day** during normal engineering hours.

## Postmortem Requirements
- A blameless postmortem document must be drafted within **48 hours** of SEV-1 or SEV-2 resolution.
- Action items marked `P0` must be assigned an owner and target sprint before the postmortem review closes.
- Postmortems are reviewed every Thursday at 14:00 UTC in the Reliability Guild meeting.
