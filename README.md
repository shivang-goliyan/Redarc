# Redarc

Automated vulnerability scanner that fingerprints network services and calculates Bayesian risk scores over time.

Most scanners tell you what's open right now. Redarc tells you what's getting worse.

## What it does

Point it at a network range. Redarc discovers hosts, scans ports, fingerprints running services against a custom signature database, matches them to known CVEs, and produces a composite risk score using Bayesian inference. Scores update with each scan — a host that's been vulnerable for six months scores higher than one with the same CVE found yesterday.

```
Network range → Host discovery → Port scan → Service fingerprint
    → CVE matching → Bayesian risk scoring → Dashboard + trends
```

## Architecture

```
┌─────────────┐     ┌──────────────────┐     ┌──────────────┐
│   Nuxt 3    │────▶│  Django / DRF    │────▶│ TimescaleDB  │
│   (SPA)     │◀────│  Daphne (ASGI)   │     │  (PG 16)     │
└─────────────┘     └────────┬─────────┘     └──────────────┘
     :3000           WS ▲    │ :8000              :5432
                        │    ▼
                   ┌─────────────┐         ┌──────────┐
                   │   Redis     │◀────────│  Celery  │
                   │  (broker +  │         │ Workers  │
                   │  channels)  │         │  (×4)    │
                   └─────────────┘         └──────────┘
                        :6379
```

For the full architecture rationale: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md)

## Tech Stack

| Layer | Tech | Why |
|-------|------|-----|
| Frontend | Vue 3 / Nuxt 3 / TypeScript / Tailwind | Reactive SPA with strong typing. Tailwind for rapid dark-theme UI. |
| Backend | Django 5 / DRF | Battle-tested ORM, migration system, and auth. DRF for REST serialization. |
| Async | Celery + Redis | Scan pipeline runs 5-30 min — can't block a request thread. |
| Database | TimescaleDB | Risk scores are time-series. `time_bucket()` makes trend queries fast. |
| Scanner | python-nmap + custom engine | nmap for host/port discovery. Custom fingerprinting for confidence scores and CPE generation. |
| Real-time | Django Channels (WebSocket) | Sub-second scan progress updates without polling. |

## Quick Start

```bash
# Clone and configure
git clone https://github.com/yourusername/redarc.git
cd redarc
cp .env.example .env

# Start everything
docker compose up --build

# In another terminal — create a user and seed demo data
docker compose exec backend python manage.py create_operator
docker compose exec backend python manage.py seed_demo
```

| Service | URL |
|---------|-----|
| Frontend | http://localhost:3000 |
| Backend API | http://localhost:8001/api/v1/ |
| TimescaleDB | localhost:5434 |
| Redis | localhost:6381 |

The demo seed creates 17 hosts across two networks, 11 CVEs, and 4 completed scans with risk evolution data. The dashboard should look populated immediately.

### First real scan

1. Log in at http://localhost:3000
2. Go to **Scans → New Scan**
3. Create a target (your local subnet, e.g. `192.168.1.0/24`)
4. Start the scan — progress updates stream in real-time via WebSocket

> **Important**: Only scan networks you own or have authorization to scan. See [SECURITY.md](SECURITY.md).

## Technical Highlights

### Custom Fingerprint Engine

Goes beyond nmap's `-sV` by sending protocol-specific probes (HTTP, SSH, SMTP, MySQL, PostgreSQL, Redis, MongoDB) and matching responses against a curated signature database. Produces confidence scores (0.0–1.0) that feed directly into the risk model.

→ [`docs/FINGERPRINT_ENGINE.md`](docs/FINGERPRINT_ENGINE.md)

### Bayesian Risk Model

```
Risk = P(exploitable) × P(impact) × 100
```

Combines CVE severity, exploit availability, network exposure, service type, and data sensitivity into a single score. Previous scan results serve as Bayesian priors — persistent risk accumulates, remediated risk decays gradually.

→ [`docs/RISK_MODEL.md`](docs/RISK_MODEL.md)

### Scan Comparison

Select two scans of the same target and see exactly what changed: hosts added/removed, ports opened/closed, version changes, new CVEs, resolved CVEs, and per-host risk deltas.

## Screenshots

<!-- TODO: add actual screenshots after UI polish -->

*Dashboard with risk heatmap and trend chart — coming soon*

## Running Tests

```bash
# Backend
docker compose exec backend pytest -v

# Lint
docker compose exec backend ruff check .

# Frontend type check
docker compose exec frontend pnpm nuxi typecheck
```

## Known Issues / Roadmap

- [ ] NVD sync pulls ~250K CVEs on first run — takes a while
- [ ] Fingerprint signature database is sparse (~30 patterns across 11 services)
- [ ] No rate limiting on API (single-user V1)
- [ ] WebSocket reconnection could be smoother on network drops
- [ ] Container runs as root for nmap raw sockets — needs capability tuning
- [ ] PDF report export planned for V2
- [ ] Alert rules (notify on risk threshold changes) partially scaffolded

## License

MIT
