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
    service_version: str | None = None
    service_product: str | None = None
    cpe: str | None = None


@dataclass
class HostResult:
    ip: str
    hostname: str | None = None
    os_guess: str | None = None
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

    def scan_ports(self, host: str, port_range: str = "1-1000") -> HostResult:
        """SYN scan with service version detection and OS fingerprinting."""
        nm = self._make_scanner()

        try:
            nm.scan(
                hosts=host,
                ports=port_range,
                arguments=f'-sS -sV -O --host-timeout {self.timeout}',
            )
        except nmap.PortScannerError as exc:
            msg = str(exc).lower()
            if 'timeout' in msg:
                raise ScanTimeout(f"port scan timed out for {host}") from exc
            raise ScanError(str(exc)) from exc

        result = HostResult(ip=host)

        if host not in nm.all_hosts():
            logger.warning("Host %s appears down during port scan", host)
            return result

        host_data = nm[host]

        # OS detection
        os_matches = host_data.get('osmatch', [])
        if os_matches:
            result.os_guess = os_matches[0].get('name')

        # hostname from reverse DNS
        hostnames = host_data.get('hostnames', [])
        for hn in hostnames:
            name = hn.get('name')
            if name and name != host:
                result.hostname = name
                break

        for proto in host_data.all_protocols():
            ports = host_data[proto]
            for port_num in sorted(ports.keys()):
                info = ports[port_num]
                result.ports.append(PortResult(
                    port=port_num,
                    protocol=proto,
                    state=info.get('state', 'unknown'),
                    service_hint=info.get('name') or None,
                    service_version=info.get('version') or None,
                    service_product=info.get('product') or None,
                    cpe=info.get('cpe') or None,
                ))

        logger.info(
            "Port scan on %s: %d ports, OS=%s",
            host, len(result.ports), result.os_guess or 'unknown',
        )
        return result
