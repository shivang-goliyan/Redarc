# Security

## Responsible Use

Redarc is a vulnerability scanner. Only use it against networks you own or have explicit written authorization to scan. Unauthorized network scanning is illegal in most jurisdictions regardless of intent.

This tool is designed for:
- Internal security auditing of your own infrastructure
- Penetration testing with proper authorization agreements
- Educational and research use in isolated lab environments

This tool is **not** designed for:
- Scanning third-party networks without authorization
- Circumventing access controls or firewall rules
- Active exploitation of discovered vulnerabilities

## Security Model

### Authentication
- JWT-based authentication (access + refresh tokens)
- Access tokens expire after 60 minutes (configurable)
- Passwords hashed with Django's PBKDF2-SHA256 (default)

### Authorization
- Users can only view/manage their own scan targets and results
- Scan creation requires authentication
- Admin endpoints restricted to staff users

### Data Handling
- Scan results stored in PostgreSQL/TimescaleDB — not encrypted at rest by default
- No PII is collected beyond user email and username
- CVE data sourced from public NVD database
- Service fingerprints (banners, probe responses) stored as-is

### Network Access
- The scanner backend requires raw socket access for nmap SYN scans
- Docker container runs as root to allow nmap to function (this is a known limitation)
- Celery workers share the same network namespace as the backend

## Known Limitations

- **Single-user design**: V1 has no role-based access control. All authenticated users are treated equally.
- **No rate limiting**: API endpoints are not rate-limited. Deploy behind a reverse proxy with rate limiting in production.
- **No TLS by default**: Docker Compose setup uses HTTP. Add nginx/Caddy with TLS for any non-local deployment.
- **Container runs as root**: Required for nmap raw sockets. Limit container capabilities in production.
- **No secret rotation**: JWT secret key is static in `.env`. Rotate manually.

## Reporting Vulnerabilities

If you find a security issue in Redarc itself, open a GitHub issue with the `security` label or email the maintainer directly. Do not include exploit details in public issues — describe the impact and we'll coordinate a fix.

## Dependencies

Security-relevant dependencies and their roles:
- `python-nmap`: Wrapper for the nmap binary (requires nmap installed in container)
- `djangorestframework-simplejwt`: JWT token handling
- `django-cors-headers`: CORS policy enforcement
- `channels`: WebSocket authentication uses the same Django session/JWT backend
- `httpx`: Used for HTTP fingerprint probes — follows no redirects by default

Run `pip audit` and `pnpm audit` regularly to check for known vulnerabilities in dependencies.
