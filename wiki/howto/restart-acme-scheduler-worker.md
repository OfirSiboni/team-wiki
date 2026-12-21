---
status: draft
sources: [raw/2026/12/20261210T143000Z-claude-nightly-queue-status-output.md]
last_verified: 2026-12-12
owner_team: platform-demo
aliases: []
---

# Restart an acme-scheduler worker

Drain and restart one queue's worker without dropping running jobs. Draft: seen once, not yet repeated by a second person.

1. Check the queue: `acmectl queue status` (raw/2026/12/20261210T143000Z-claude-nightly-queue-status-output.md)
2. Restart gracefully: `acmectl worker restart --graceful --queue reports`. It waits for running jobs, releases leases, then starts the worker. (raw/2026/12/20261210T143000Z-claude-nightly-queue-status-output.md)
3. Re-check `acmectl queue status`.

Background: [[acme-scheduler]], [[job-lease]].
