---
status: verified
sources: [raw/2026/12/20261203T101500Z-dana-scheduler-config-dump.md, raw/2026/12/20261210T143000Z-claude-nightly-queue-status-output.md]
last_verified: 2026-12-12
verified_by: dana
owner_team: platform-demo
aliases: [scheduler, acme]
---

# acme-scheduler

Fictional demo job scheduler: runs queued jobs on workers using time-limited leases, with a dead-letter queue for jobs that keep failing.

## Behavior
- A tick runs every 5 seconds. (raw/2026/12/20261203T101500Z-dana-scheduler-config-dump.md)
- Jobs are retried up to `max_attempts: 3` times. (raw/2026/12/20261203T101500Z-dana-scheduler-config-dump.md)
- Three queues are configured: `default` (8 workers' concurrency), `reports` (2), `dlq` (0, nothing consumes it). (raw/2026/12/20261203T101500Z-dana-scheduler-config-dump.md)
- `acmectl queue status` shows PENDING, RUNNING, LEASED and DEAD counts per queue. (raw/2026/12/20261210T143000Z-claude-nightly-queue-status-output.md)
- Each running job holds a lease; see [[job-lease]].

## acmectl
The command-line client. `acmectl config show` prints the effective config; `acmectl queue status` shows queue counts; `acmectl worker restart --graceful --queue <q>` drains and restarts a queue's worker. See [[restart-acme-scheduler-worker]].

## Tick
One pass of the scheduler loop that finds due jobs and hands them to workers; every 5 seconds. (raw/2026/12/20261203T101500Z-dana-scheduler-config-dump.md)

## Dead-letter queue
The `dlq` queue holds jobs that used up their attempts. It has concurrency 0, so nothing processes it automatically; 4 dead jobs were present on 2026-12-10. (raw/2026/12/20261203T101500Z-dana-scheduler-config-dump.md, raw/2026/12/20261210T143000Z-claude-nightly-queue-status-output.md)
