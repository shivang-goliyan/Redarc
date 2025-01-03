# Redarc

Automated vulnerability scanner that fingerprints network services and calculates Bayesian risk scores over time.

## What it does

Point it at a network range. Redarc discovers hosts, scans ports, fingerprints running services against a signature database, matches them to known CVEs, and produces a composite risk score using Bayesian inference. Scores update with each scan — so you can track how your attack surface changes, not just what it looks like right now.

## Stack

- **Frontend:** Vue 3 / Nuxt 3 / TypeScript / Tailwind
- **Backend:** Django 5 / DRF / Celery
- **Database:** TimescaleDB (risk scores as time-series)
- **Scanner:** python-nmap + custom fingerprint engine

## Setup

```bash
cp .env.example .env
docker compose up --build
```

Backend API: `http://localhost:8000/api/v1/`
Frontend: `http://localhost:3000`

Create a user:
```bash
docker compose exec backend python manage.py createsuperuser
```

## Known Issues / Roadmap

- [ ] NVD sync pulls ~250K CVEs on first run — takes a while
- [ ] Fingerprint signature database is sparse, needs manual curation
- [ ] No rate limiting on API (single-user V1)
- [ ] WebSocket reconnection could be smoother
- [ ] PDF report export planned for V2

## License

MIT
