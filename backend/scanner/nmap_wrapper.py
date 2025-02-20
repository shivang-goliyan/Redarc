import logging
from dataclasses import dataclass, field

import nmap

from django.conf import settings

logger = logging.getLogger(__name__)


class ScanError(Exception):
    pass


class NmapNotFound(ScanError):
    pass


class ScanTimeout(ScanError):
    pass


class InvalidTarget(ScanError):
    pass


@dataclass
class PortResult:
    port: int
    protocol: str
    state: str
    service_hint: str | None = None


@dataclass
class HostResult:
    ip: str
    hostname: str | None = None
    ports: list[PortResult] = field(default_factory=list)


class NmapScanner:
    def __init__(self, timeout: int = 300) -> None:
        self.timeout = timeout
        self.nmap_path = getattr(settings, 'NMAP_PATH', '/usr/bin/nmap')

    def _make_scanner(self) -> nmap.PortScanner:
        try:
            return nmap.PortScanner(nmap_search_path=(self.nmap_path,))
        except nmap.PortScannerError as exc:
            raise NmapNotFound(f"nmap binary not found at {self.nmap_path}") from exc

    def discover_hosts(self, target: str) -> list[str]:
        """Ping sweep to find live hosts on the target network."""
        nm = self._make_scanner()

        try:
            nm.scan(
                hosts=target,
                arguments=f'-sn --host-timeout {self.timeout}',
            )
        except nmap.PortScannerError as exc:
            msg = str(exc).lower()
            if 'failed to resolve' in msg or 'invalid' in msg:
                raise InvalidTarget(f"bad target: {target}") from exc
            if 'timeout' in msg:
                raise ScanTimeout(f"host discovery timed out for {target}") from exc
            raise ScanError(str(exc)) from exc

        hosts = list(nm.all_hosts())
        logger.info("Discovery found %d hosts on %s", len(hosts), target)
        return hosts
