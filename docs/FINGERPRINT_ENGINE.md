# Fingerprint Engine

The fingerprint engine identifies what software is running behind each open port. It goes beyond nmap's basic service hints by sending protocol-specific probes and matching responses against a curated signature database.

## Why not just nmap -sV?

Nmap's service detection is mature, but it's a black box from our perspective:

- **Speed**: `-sV` adds 5-15 seconds per host. Our async probes run in parallel with a 5s timeout each.
- **Confidence scores**: Nmap gives a binary match/no-match. We produce a float confidence (0.0–1.0) that feeds directly into the Bayesian risk model downstream.
- **Raw response storage**: Every probe response is saved. This lets us improve signatures later without re-scanning.
- **Custom signatures**: Adding a new service is a JSON entry, not a rebuild of nmap's `nmap-service-probes` file.

The tradeoff is maintenance. Our signature database is smaller than nmap's 11,000+ probes. We're not trying to replace nmap — we use its service hints as fallback for protocol guessing.

## Architecture

```
Port (open)
  │
  ├─ Protocol guess (port number + nmap hint)
  │
  ├─ Protocol-specific probe
  │    ├─ HTTP: GET / → headers + body
  │    ├─ SSH: read banner line
  │    ├─ SMTP: read banner + EHLO
  │    ├─ MySQL: read greeting packet
  │    ├─ PostgreSQL: SSLRequest + StartupMessage
  │    ├─ Redis: INFO command
  │    └─ MongoDB: isMaster OP_QUERY
  │
  ├─ Signature matching (regex per probe)
  │
  ├─ Confidence scoring
  │
  └─ CPE string generation
```

All probes use a 5-second timeout. Connection failures return `None` — they don't fail the scan.

## Signature Format

Each signature in `signatures.json`:

```json
{
  "service": "nginx",
  "vendor": "nginx",
  "product": "nginx",
  "protocol": "http",
  "probes": [
    {
      "type": "http_header",
      "description": "Server header match",
      "match": "^nginx/?(.*)$",
      "header": "server",
      "version_group": 1,
      "confidence": 0.95
    }
  ]
}
```

| Field | Description |
|-------|-------------|
| `service` | Internal name used in `ServiceFingerprint.service_name` |
| `vendor` / `product` | Used for CPE string: `cpe:2.3:a:{vendor}:{product}:{version}:...` |
| `protocol` | Which probe type to use: `http`, `ssh`, `smtp`, `mysql`, `postgresql`, `redis`, `mongodb` |
| `probes[].type` | Probe subtype — `http_header`, `http_body`, or `banner` |
| `probes[].match` | Regex pattern (Python `re` syntax, case-insensitive) |
| `probes[].header` | For `http_header` type only — which header to check |
| `probes[].version_group` | Capture group index for version extraction. `null` = no version. |
| `probes[].confidence` | Base confidence (0.0–1.0) before quality adjustment |

## Matching Algorithm

```
for each signature where signature.protocol == probed_protocol:
    for each probe in signature.probes:
        text = extract_text(response, probe.type)
        match = regex_search(probe.match, text)
        if match:
            version = match.group(probe.version_group) if version_group else None
            quality = 1.0 if version else 0.7
            confidence = probe.confidence × quality
            track as candidate

return candidate with highest confidence
```

Key decisions:
- Only one result per port (the best match). Multiple signatures can compete.
- Version extraction boosts confidence by 43% (1.0 vs 0.7 quality multiplier). Knowing "nginx" is less useful than knowing "nginx/1.24.0".
- Within a signature, all probes are tried. A body match can supplement a missing header.

## Confidence Scoring — Worked Example

Target: `192.168.1.10:80`

**Probe**: HTTP GET / returns:
```
HTTP/1.1 200 OK
Server: nginx/1.24.0
Content-Type: text/html
...
<center>nginx/1.24.0</center>
```

**Matching**:

| Probe | Base Confidence | Version Found | Quality | Final |
|-------|----------------|---------------|---------|-------|
| `http_header` (server) | 0.95 | `1.24.0` (group 1) | 1.0 | **0.95** |
| `http_body` (error page) | 0.85 | `1.24.0` (group 1) | 1.0 | 0.85 |
| `http_body` (welcome title) | 0.70 | — | 0.7 | 0.49 |

**Winner**: `http_header` probe → nginx 1.24.0 @ 95% confidence

**CPE**: `cpe:2.3:a:nginx:nginx:1.24.0:*:*:*:*:*:*:*`

## Protocol Probes

### HTTP
Sends `GET /` using httpx with TLS for ports 443/8443. Captures response headers (lowercased) and first 4KB of body. Follows no redirects — we want the raw server response.

### SSH
Opens TCP connection and reads the first line. SSH servers send their banner immediately: `SSH-2.0-OpenSSH_9.6p1 Ubuntu-3ubuntu13`.

### SMTP
Reads the initial banner (220 line), then sends `EHLO redarc.local` and reads the response. Finally sends `QUIT`. Both banner and EHLO response are concatenated for matching.

### MySQL
Opens TCP and reads the greeting packet. MySQL sends a handshake packet containing the version string in the first ~50 bytes, followed by the auth method name.

### PostgreSQL
Sends an SSL negotiation request first (standard practice), then a StartupMessage with a dummy user. The server typically responds with an auth request or error message that may contain the version string.

### Redis
Sends `INFO` using RESP protocol framing (`*1\r\n$4\r\nINFO\r\n`). The response contains `redis_version:X.Y.Z` among other server metadata. Sends `QUIT` when done. If auth is required, we get `-NOAUTH` which still identifies it as Redis.

### MongoDB
Sends an `isMaster` command using the legacy OP_QUERY wire protocol (opcode 2004) against `admin.$cmd`. The response is BSON containing a `version` field. This works even on unauthenticated connections.

## Adding a New Service

1. Add a signature entry to `signatures/signatures.json`
2. If the service uses a new protocol, add a `_probe_<protocol>` method to `FingerprintEngine`
3. Register the probe in `_run_probe`'s dispatch map
4. Add port → protocol mappings in `PORT_PROTOCOL_MAP` if needed
5. Add vendor mapping in `VENDOR_MAP`
6. Write a test with a sample response

No Django migrations needed. Signature changes take effect on next engine instantiation.

## Limitations

- **No UDP probes** yet. DNS, SNMP, and DHCP would need dgram sockets. Planned for a future phase.
- **TLS certificate inspection** isn't done. Could extract org/CN for additional fingerprinting.
- **Version accuracy** depends entirely on what the server reveals. Hardened configs that strip version info will match at lower confidence.
- **Signature coverage** is limited to ~11 services. Common services (lighttpd, caddy, haproxy, etc.) will return no match.
- **Single probe per protocol**. We don't retry with different payloads if the first probe fails.

## Comparison with nmap -sV

| | Redarc Fingerprint Engine | nmap -sV |
|---|---|---|
| Probe count | ~30 patterns across 11 services | 11,000+ probes |
| Speed | 5s timeout, async parallel | 5-15s per host, sequential |
| Output | Confidence score + raw response | Binary match with version |
| Extensibility | JSON config | nmap-service-probes file |
| Accuracy | Good for common services | Excellent across the board |
| Dependencies | httpx + stdlib | nmap binary |

We use nmap's service hint (`nmap_service` field from port scan) to help select the right probe protocol. The two systems complement each other rather than compete.
