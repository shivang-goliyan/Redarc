from dataclasses import dataclass, field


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
