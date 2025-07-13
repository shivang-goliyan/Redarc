# Architecture

## System Overview

```
                           ┌─────────────┐
                           │   Browser   │
                           └──────┬──────┘
                                  │
                    HTTP (REST)   │   WebSocket
                   ┌──────────────┼──────────────┐
                   ▼              ▼               │
            ┌─────────────────────────────┐       │
            │   Nuxt 3 (SPA, port 3000)   │       │
            │   Vue 3 + Pinia + ECharts   │       │
            └─────────────┬───────────────┘       │
                          │ $fetch → /api/v1/     │
                          ▼                       ▼
            ┌─────────────────────────────────────────┐
            │   Django / Daphne (ASGI, port 8000)     │
            │                                         │
            │  ┌──────────┐  ┌───────────┐  ┌──────┐ │
            │  │ DRF Views│  │ Channels  │  │ Auth │ │
            │  │ (REST)   │  │(WebSocket)│  │(JWT) │ │
            │  └────┬─────┘  └─────┬─────┘  └──────┘ │
            │       │              │                  │
            └───────┼──────────────┼──────────────────┘
                    │              │
          ┌─────────┼──────────────┼──────────┐
          │         ▼              ▼          │
          │  ┌───────────┐  ┌───────────┐    │
          │  │   Redis   │  │   Redis   │    │
          │  │  DB 0:    │  │  DB 2:    │    │
          │  │  Celery   │  │ Channels  │    │
          │  │  broker   │  │  layer    │    │
          │  └─────┬─────┘  └───────────┘    │
          │        │                         │
          │        ▼                         │
          │  ┌───────────────────────┐       │
          │  │  Celery Worker (x4)  │       │
          │  │                       │       │
          │  │  discover → port_scan │       │
          │  │  → fingerprint → cve  │       │
          │  │  → risk_score → done  │       │
          │  └───────────┬───────────┘       │
          │              │                   │
          │              ▼                   │
          │  ┌───────────────────────┐       │
          │  │     TimescaleDB      │       │
          │  │  (PostgreSQL 16 +    │       │
          │  │   timescaledb ext)   │       │
          │  └───────────────────────┘       │
          │                                  │
          │  ┌───────────────────────┐       │
          │  │    Celery Beat       │       │
          │  │  (scheduler)          │       │
          │  │  - daily NVD sync    │       │
          │  │  - hourly stale scan │       │
          │  │    cleanup           │       │
          │  └───────────────────────┘       │
          │                                  │
          └──── Docker Compose ──────────────┘
```

## Why a monolith

There's one data flow: scan → process → store → display. No microservices needed. Celery handles the async work. Django handles the API and ORM. That's it.

Splitting the scanner into a separate service would add network overhead, message serialization, deployment complexity, and a second database connection pool — all for zero functional benefit at this scale. The scanner already runs as an async Celery task chain, which gives us the same concurrency benefits without the infrastructure tax.

## Data flow: scan lifecycle

```
1. User creates a scan via POST /api/v1/scanner/scans/
      │
2. View validates target, checks for duplicate active scans
      │
3. Celery chain dispatched:
      │
      ├─ task_discover     nmap -sn → find live hosts
      │       │            Progress: 0-15%
      │       ▼
      ├─ task_port_scan    nmap -sS → enumerate open ports
      │       │            Progress: 15-40%
      │       ▼
      ├─ task_fingerprint  Custom probes → identify services
      │       │            Progress: 40-60%
      │       ▼
      ├─ task_cve_lookup   CPE matching → find known vulns
      │       │            Progress: 60-80%
      │       ▼
      ├─ task_risk_score   Bayesian model → score each host
      │       │            Progress: 80-95%
      │       ▼
      └─ task_complete     Mark scan completed
                           Progress: 100%

Each step pushes progress via Channel layer → WebSocket → frontend
```

## Key design decisions

### TimescaleDB over plain Postgres

Risk scores are time-series data. The scan comparison feature and trend charts use `time_bucket()` for aggregation, which is dramatically faster than `date_trunc()` + `GROUP BY` on large datasets. The `RiskScore` table is configured as a hypertable with automatic chunking.

Could fall back to vanilla PostgreSQL if TimescaleDB isn't available — the queries work with `date_trunc()`, just slower at scale.

### Redis: three logical databases

Single Redis instance, three logical databases to avoid key collision without the overhead of multiple Redis instances:

| DB | Purpose | Why separate |
|----|---------|-------------|
| 0 | Celery broker + result backend | High throughput, different TTL needs |
| 1 | Django cache framework | General caching, can flush without affecting Celery |
| 2 | Channels layer (WebSocket) | Group messaging, different lifecycle than cache |

### Celery chain vs. single task

The scan pipeline is a Celery `chain`, not a single monolithic task. This gives us:
- **Granular progress**: Each step can report % complete independently
- **Partial results**: If fingerprinting fails, we still have port scan data
- **Retryability**: Individual steps can retry without restarting the whole scan
- **Timeout isolation**: Port scanning gets 30 minutes, fingerprinting gets 10

The tradeoff is complexity in error handling — a failed step must propagate correctly and mark the scan as failed.

### JWT over session auth

The frontend is a SPA (Nuxt with `ssr: false`). Session cookies require CSRF handling and don't work cleanly with WebSocket auth. JWT tokens are stored in localStorage and sent as `Authorization: Bearer` headers, which works identically for REST and WebSocket connections.

Access tokens expire in 60 minutes. Refresh flow is handled client-side.

### WebSocket for scan progress

Polling would work but adds unnecessary load during active scans. A scan can take 5-30 minutes — that's a lot of polling requests. WebSocket gives us sub-second progress updates with a single persistent connection per active scan.

The Channel layer uses Redis (DB 2) for group messaging. Each scan gets a group named `scan_{scan_id}`. When a Celery task completes a step, it pushes progress to the group.

## Scaling limitations

This architecture handles single-user or small-team workloads. For larger deployments:

- **Celery workers**: Scale horizontally by adding more workers. Current default is 4 concurrent.
- **Database**: Single TimescaleDB instance. Would need read replicas for heavy dashboard usage.
- **WebSocket**: Single Daphne instance. Would need a load balancer with sticky sessions or a shared Channel layer backend.
- **Scanner**: nmap requires root/capabilities. Each worker process can only run one scan at a time per thread.
- **NVD sync**: Pulls ~250K CVEs on first run. Subsequent syncs are incremental.

## Error handling

Scan failures are handled at two levels:

1. **Task level**: Each Celery task catches exceptions, updates the Scan status to `failed`, and stores the error message. The WebSocket consumer receives a `scan_failed` event.

2. **API level**: Custom exception handler (`redarc/exceptions.py`) wraps all DRF errors in a consistent `{ error: { code, message } }` format. Validation errors get HTTP 400, auth errors get 401, permission errors get 403.

Unhandled exceptions in Celery tasks are caught by the `task_complete` callback, which marks the scan as failed with a generic error message rather than exposing stack traces.
