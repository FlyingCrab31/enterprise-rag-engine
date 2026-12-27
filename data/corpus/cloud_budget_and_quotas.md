AUDIENCE: engineer | security_lead
POLICY_ID: cloud_quotas
POLICY_VERSION: 2026.1
EFFECTIVE_DATE: 2026-02-10
STATUS: active

# Kinetix Systems — Cloud Budget & Sandbox Quotas

## Developer Sandbox Limits
- Each engineer has a monthly cloud sandbox budget of **$250 USD** for non-production experiments.
- Idle GPU instances in `dev` or `sandbox` environments with less than 5% utilization for **2 hours** are automatically stopped by the FinOps reaper.

## Approval Thresholds
- New dedicated GPU clusters or reserved instances exceeding **$2,000 USD/month** require written sign-off from the Platform FinOps lead and Engineering Director.
- S3 buckets in staging environments enforce a **30-day lifecycle expiration** rule unless tagged `retention=exempt`.
