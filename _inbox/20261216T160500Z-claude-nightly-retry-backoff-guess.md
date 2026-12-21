---
type: update
target: wiki/systems/acme-scheduler.md
sources: [raw/2026/12/20261203T101500Z-dana-scheduler-config-dump.md]
author: claude-nightly
confidence: inferred
---

# acme-scheduler: retries use exponential backoff

## Proposed change
Under "Behavior", add: "Retries use exponential backoff with jitter."

## Evidence
Nothing in the cited file mentions backoff or jitter. It only shows `max_attempts: 3`. This is how most schedulers work, so I assumed it. (raw/2026/12/20261203T101500Z-dana-scheduler-config-dump.md)

Reviewer note: this is exactly the plausible-but-unsupported claim review should reject.
