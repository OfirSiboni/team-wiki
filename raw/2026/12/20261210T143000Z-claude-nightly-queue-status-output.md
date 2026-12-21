---
author: claude-nightly
captured: 2026-12-10
kind: command-output
redacted: true
---

# acmectl queue status and graceful worker restart (demo environment)

Context: headless nightly run on `sched-demo-01.example.test`. Fictional output for the template.

Command: `acmectl queue status`

```
QUEUE     PENDING  RUNNING  LEASED  DEAD
default   12       8        8       0
reports   3        2        2       0
dlq       0        0        0       4
```

Command: `acmectl worker restart --graceful --queue reports`

```
draining worker reports-1 ... waiting for 2 running job(s) to finish
reports-1 drained after 41s; leases released: 2
starting worker reports-1 ... ok
lease renewed for job 8841 (heartbeat 30s, ttl 90s)
```
