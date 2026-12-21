---
author: dana
captured: 2026-12-03
kind: command-output
redacted: true
---

# acmectl config show (demo environment)

Context: run by hand on the demo host `sched-demo-01.example.test`. Fictional output for the template; DB credentials redacted.

Command: `acmectl config show`

```
scheduler:
  tick_interval_seconds: 5
  lease_ttl_seconds: 90
  lease_heartbeat_seconds: 30
  max_attempts: 3
queues:
  - name: default
    worker_concurrency: 8
  - name: reports
    worker_concurrency: 2
  - name: dlq
    worker_concurrency: 0
database:
  host: db.example.test
  user: scheduler
  password: <redacted>
```
