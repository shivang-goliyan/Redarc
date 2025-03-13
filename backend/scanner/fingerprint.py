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

