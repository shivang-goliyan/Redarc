import asyncio
import json
import logging
import re
import struct
from dataclasses import dataclass
from pathlib import Path

import httpx

logger = logging.getLogger(__name__)

PROBE_TIMEOUT = 5

# port → protocol mapping for probe selection
PORT_PROTOCOL_MAP: dict[int, str] = {
    22: 'ssh',
    25: 'smtp', 465: 'smtp', 587: 'smtp',
    80: 'http', 8080: 'http', 8443: 'http', 8000: 'http', 8888: 'http',
    443: 'http',
    3306: 'mysql',
    5432: 'postgresql',
    6379: 'redis',
    27017: 'mongodb',
}

VENDOR_MAP: dict[str, str] = {
    'nginx': 'nginx',
    'apache': 'apache',
    'iis': 'microsoft',
    'tomcat': 'apache',
    'openssh': 'openbsd',
    'postfix': 'postfix',
    'exim': 'exim',
    'mysql': 'oracle',
    'postgresql': 'postgresql',
    'redis': 'redis',
    'mongodb': 'mongodb',
}


@dataclass
class FingerprintResult:
    service_name: str
    service_version: str | None
    confidence: float
    probe_type: str
    raw_response: str
    cpe_string: str | None


class FingerprintEngine:
    def __init__(self, signatures_path: str | Path | None = None) -> None:
        if signatures_path is None:
            signatures_path = Path(__file__).parent / 'signatures' / 'signatures.json'
        self.signatures_path = Path(signatures_path)
        self._signatures: list[dict] = []
        self._load_signatures()

    def _load_signatures(self) -> None:
        with open(self.signatures_path) as f:
            data = json.load(f)
        self._signatures = data.get('signatures', [])
        logger.debug("Loaded %d signatures from %s", len(self._signatures), self.signatures_path)

    def _guess_protocol(self, port: int, nmap_hint: str | None = None) -> str:
        """Determine which protocol probe to use for a given port."""
        if nmap_hint:
            hint = nmap_hint.lower()
            if hint in ('http', 'https', 'http-proxy'):
                return 'http'
            if hint == 'ssh':
                return 'ssh'
            if hint in ('smtp', 'smtps', 'submission'):
                return 'smtp'
            if hint == 'mysql':
                return 'mysql'
            if hint in ('postgresql', 'postgres'):
                return 'postgresql'
            if hint == 'redis':
                return 'redis'
            if hint in ('mongodb', 'mongod'):
                return 'mongodb'
        return PORT_PROTOCOL_MAP.get(port, 'unknown')


    async def _probe_http(self, host: str, port: int) -> dict[str, str]:
        """Send GET / and return headers + body."""
        scheme = 'https' if port in (443, 8443) else 'http'
        url = f"{scheme}://{host}:{port}/"

        async with httpx.AsyncClient(verify=False, timeout=PROBE_TIMEOUT, follow_redirects=False) as client:
            resp = await client.get(url)
            headers = {k.lower(): v for k, v in resp.headers.items()}
            body = resp.text[:4096]
            return {'headers': headers, 'body': body, 'status': str(resp.status_code)}


    async def _probe_ssh(self, host: str, port: int) -> bytes:
        reader, writer = await asyncio.wait_for(
            asyncio.open_connection(host, port),
            timeout=PROBE_TIMEOUT,
        )
        try:
            banner = await asyncio.wait_for(reader.readline(), timeout=PROBE_TIMEOUT)
            return banner
        finally:
            writer.close()
            await writer.wait_closed()

    async def _probe_smtp(self, host: str, port: int) -> bytes:
        reader, writer = await asyncio.wait_for(
            asyncio.open_connection(host, port),
            timeout=PROBE_TIMEOUT,
        )
        try:
            banner = await asyncio.wait_for(reader.read(1024), timeout=PROBE_TIMEOUT)
            writer.write(b'EHLO redarc.local\r\n')
            await writer.drain()
            ehlo_resp = await asyncio.wait_for(reader.read(2048), timeout=PROBE_TIMEOUT)
            return banner + ehlo_resp
        finally:
            writer.write(b'QUIT\r\n')
            await writer.drain()
            writer.close()
            await writer.wait_closed()


    async def _probe_mysql(self, host: str, port: int) -> bytes:
        reader, writer = await asyncio.wait_for(
            asyncio.open_connection(host, port),
            timeout=PROBE_TIMEOUT,
        )
        try:
            greeting = await asyncio.wait_for(reader.read(1024), timeout=PROBE_TIMEOUT)
            return greeting
        finally:
            writer.close()
            await writer.wait_closed()

    async def _probe_postgresql(self, host: str, port: int) -> bytes:
        reader, writer = await asyncio.wait_for(
            asyncio.open_connection(host, port),
            timeout=PROBE_TIMEOUT,
        )
        try:
            # send SSLRequest (length=8, code=80877103)
            writer.write(struct.pack('!II', 8, 80877103))
            await writer.drain()
            ssl_resp = await asyncio.wait_for(reader.read(1), timeout=PROBE_TIMEOUT)

            # send StartupMessage with dummy user to trigger error containing version
            user = b'redarc\x00'
            db = b'redarc\x00'
            payload = b'\x00\x03\x00\x00user\x00' + user + b'database\x00' + db + b'\x00'
            length = 4 + len(payload)
            writer.write(struct.pack('!I', length) + payload)
            await writer.drain()

            resp = await asyncio.wait_for(reader.read(4096), timeout=PROBE_TIMEOUT)
            return ssl_resp + resp
        finally:
            writer.close()
            await writer.wait_closed()


    async def _probe_redis(self, host: str, port: int) -> bytes:
        reader, writer = await asyncio.wait_for(
            asyncio.open_connection(host, port),
            timeout=PROBE_TIMEOUT,
        )
        try:
            writer.write(b'*1\r\n$4\r\nINFO\r\n')
            await writer.drain()
            resp = await asyncio.wait_for(reader.read(8192), timeout=PROBE_TIMEOUT)
            return resp
        finally:
            writer.write(b'*1\r\n$4\r\nQUIT\r\n')
            await writer.drain()
            writer.close()
            await writer.wait_closed()

    async def _probe_mongodb(self, host: str, port: int) -> bytes:
        """Send an isMaster command using MongoDB wire protocol (OP_QUERY)."""
        reader, writer = await asyncio.wait_for(
            asyncio.open_connection(host, port),
            timeout=PROBE_TIMEOUT,
        )
        try:
            # minimal isMaster query in OP_QUERY format
            # BSON document: {"isMaster": 1}
            doc = (
                b'\x15\x00\x00\x00'  # doc length = 21
                b'\x10'              # type: int32
                b'isMaster\x00'      # field name
                b'\x01\x00\x00\x00'  # value: 1
                b'\x00'              # terminator
            )
            ns = b'admin.$cmd\x00'
            # OP_QUERY header
            flags = struct.pack('<I', 0)
            skip = struct.pack('<I', 0)
            ret = struct.pack('<I', 1)
            body = flags + ns + skip + ret + doc

            request_id = 1
            response_to = 0
            op_code = 2004  # OP_QUERY
            msg_len = 16 + len(body)
            header = struct.pack('<IIII', msg_len, request_id, response_to, op_code)

            writer.write(header + body)
            await writer.drain()

            resp = await asyncio.wait_for(reader.read(8192), timeout=PROBE_TIMEOUT)
            return resp
        finally:
            writer.close()
            await writer.wait_closed()


    async def _run_probe(self, host: str, port: int, protocol: str) -> dict | bytes | None:
        """Dispatch to the correct probe. Returns None on failure."""
        probe_map = {
            'http': self._probe_http,
            'ssh': self._probe_ssh,
            'smtp': self._probe_smtp,
            'mysql': self._probe_mysql,
            'postgresql': self._probe_postgresql,
            'redis': self._probe_redis,
            'mongodb': self._probe_mongodb,
        }
        probe_fn = probe_map.get(protocol)
        if not probe_fn:
            return None

        try:
            return await probe_fn(host, port)
        except (OSError, asyncio.TimeoutError, httpx.HTTPError) as exc:
            logger.debug("Probe %s failed for %s:%d — %s", protocol, host, port, exc)
            return None


    def _match_signatures(self, protocol: str, probe_data: dict | bytes) -> FingerprintResult | None:
        """Match probe response against all signatures for this protocol."""
        best: FingerprintResult | None = None

        for sig in self._signatures:
            if sig['protocol'] != protocol:
                continue

            for probe_def in sig['probes']:
                text = self._extract_text(probe_data, probe_def)
                if text is None:
                    continue

                m = re.search(probe_def['match'], text, re.IGNORECASE)
                if not m:
                    continue

                version = None
                vg = probe_def.get('version_group')
                if vg is not None:
                    try:
                        version = m.group(vg)
                        if version == '':
                            version = None
                    except IndexError:
                        version = None

                base_conf = probe_def['confidence']
                # exact version > partial > no version
                if version:
                    quality = 1.0
                else:
                    quality = 0.7

                confidence = base_conf * quality

                raw = self._raw_summary(probe_data)
                cpe = self._build_cpe(sig, version)

                result = FingerprintResult(
                    service_name=sig['service'],
                    service_version=version,
                    confidence=confidence,
                    probe_type=probe_def['type'],
                    raw_response=raw[:2048],
                    cpe_string=cpe,
                )

                if best is None or confidence > best.confidence:
                    best = result

        return best

    def _extract_text(self, probe_data: dict | bytes, probe_def: dict) -> str | None:
        ptype = probe_def['type']

        if isinstance(probe_data, dict):
            if ptype == 'http_header':
                header = probe_def.get('header', '').lower()
                return probe_data.get('headers', {}).get(header)
            if ptype == 'http_body':
                return probe_data.get('body')
            return None

        # bytes-based probes
        if isinstance(probe_data, (bytes, bytearray)):
            try:
                return probe_data.decode('utf-8', errors='replace')
            except Exception:
                return probe_data.hex()

        return None

    def _raw_summary(self, probe_data: dict | bytes) -> str:
        if isinstance(probe_data, dict):
            parts = []
            if 'status' in probe_data:
                parts.append(f"HTTP {probe_data['status']}")
            for k, v in probe_data.get('headers', {}).items():
                parts.append(f"{k}: {v}")
            return '\n'.join(parts)
        if isinstance(probe_data, (bytes, bytearray)):
            return probe_data.decode('utf-8', errors='replace')[:2048]
        return str(probe_data)[:2048]


    def _build_cpe(self, sig: dict, version: str | None) -> str | None:
        vendor = sig.get('vendor', '*')
        product = sig.get('product', sig['service'])
        v = version or '*'
        return f"cpe:2.3:a:{vendor}:{product}:{v}:*:*:*:*:*:*:*"

    async def fingerprint_port(
        self, host: str, port: int, protocol: str | None = None, nmap_hint: str | None = None
    ) -> FingerprintResult | None:
        """Probe a single port and match against signatures."""
        if protocol is None:
            protocol = self._guess_protocol(port, nmap_hint)

        if protocol == 'unknown':
            return None

        probe_data = await self._run_probe(host, port, protocol)
        if probe_data is None:
            return None

        return self._match_signatures(protocol, probe_data)

    async def fingerprint_host(
        self, host: str, ports: list[dict]
    ) -> list[FingerprintResult]:
        """
        Fingerprint all ports on a host concurrently.

        ports: list of dicts with keys 'port', 'protocol' (tcp/udp), 'nmap_service'.
        """
        tasks = []
        for p in ports:
            port_num = p['port']
            nmap_hint = p.get('nmap_service')
            tasks.append(self.fingerprint_port(host, port_num, nmap_hint=nmap_hint))

        results_raw = await asyncio.gather(*tasks, return_exceptions=True)

        results: list[FingerprintResult] = []
        for r in results_raw:
            if isinstance(r, FingerprintResult):
                results.append(r)
            elif isinstance(r, Exception):
                logger.debug("Fingerprint task exception: %s", r)

        results.sort(key=lambda r: r.confidence, reverse=True)
        return results

