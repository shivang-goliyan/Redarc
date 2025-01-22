# Architecture

## Why a monolith

There's one data flow: scan → process → store → display. No microservices needed. Celery handles the async work. Django handles the API and ORM. That's it.

## Data flow

```
User creates scan target
  → POST /api/v1/scanner/scans/
    → Celery chain kicks off:
      1. Host discovery (nmap -sn)
      2. Port scan (nmap -sS)
      3. Fingerprinting (custom probes against signature DB)
      4. CVE lookup (match CPE strings against local NVD cache)
      5. Risk scoring (Bayesian model)
    → Each step pushes progress via WebSocket
    → Results stored in TimescaleDB
  → Frontend polls/receives updates and renders
```

## Why TimescaleDB over plain Postgres

Risk scores are time-series. The scan comparison feature and trend charts both use `time_bucket()` for aggregation. Could fall back to `date_trunc()` on vanilla Postgres if needed.

## Redis usage

Single Redis instance, three logical databases:
- DB 0: Celery broker + result backend
- DB 1: Django cache
- DB 2: Channels layer (WebSocket)
