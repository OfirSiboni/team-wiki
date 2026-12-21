---
type: update
target: wiki/concepts/job-lease.md
sources: [raw/2026/12/20261210T143000Z-claude-nightly-queue-status-output.md]
author: claude-nightly
confidence: observed
---

# job-lease: heartbeat renews the lease during a running job

## Proposed change
Under the bullet list in "Job lease", add:
- A running job's lease is renewed on each heartbeat (observed: "lease renewed for job 8841 (heartbeat 30s, ttl 90s)").

## Evidence
> lease renewed for job 8841 (heartbeat 30s, ttl 90s)

(raw/2026/12/20261210T143000Z-claude-nightly-queue-status-output.md)
