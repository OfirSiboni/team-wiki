---
status: draft
sources: [raw/2026/12/20261203T101500Z-dana-scheduler-config-dump.md, raw/2026/12/20261210T143000Z-claude-nightly-queue-status-output.md]
last_verified: 2026-12-12
owner_team: platform-demo
aliases: [lease]
---

# Job lease

A time-limited claim a worker holds on a running job in [[acme-scheduler]]; if the lease expires the job can be handed to another worker.

- Lease TTL is 90 seconds. (raw/2026/12/20261203T101500Z-dana-scheduler-config-dump.md)
- Heartbeat interval is 30 seconds. (raw/2026/12/20261203T101500Z-dana-scheduler-config-dump.md)
- A graceful worker restart releases its leases. (raw/2026/12/20261210T143000Z-claude-nightly-queue-status-output.md)
