# Glossary

Term, short definition, link to the page. Unknown term? It is not in the wiki: ask, or file a `question` entry. Don't guess.

- **acme-scheduler** (aka scheduler): fictional demo job scheduler used as the example system here. → [[acme-scheduler]]
- **acmectl**: command-line client for acme-scheduler (config, queue status, worker restart). → [[acme-scheduler#acmectl]]
- **dead-letter queue (dlq)**: queue holding jobs that exhausted their attempts; nothing consumes it automatically. → [[acme-scheduler#dead-letter-queue]]
- **job lease**: time-limited claim a worker holds on a running job (90s TTL, 30s heartbeat; draft). → [[job-lease]]
- **tick**: one 5-second pass of the scheduler loop that finds due jobs. → [[acme-scheduler#tick]]
