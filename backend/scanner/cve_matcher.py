import logging
import re
from dataclasses import dataclass

from django.db.models import TextField
from django.db.models.functions import Cast

from .models import CVE, HostCVE, ServiceFingerprint

logger = logging.getLogger(__name__)


@dataclass
class CVEMatch:
    cve: CVE
    confidence: float


def parse_cpe(cpe_string: str | None) -> tuple[str, str, str] | None:
    """Extract (vendor, product, version) from a CPE 2.3 string."""
    if not cpe_string:
        return None
    parts = cpe_string.split(':')
    if len(parts) < 6 or parts[0] != 'cpe' or parts[1] != '2.3':
        return None
    return parts[3], parts[4], parts[5]


def _parse_version(version: str) -> list[int | str]:
    segments = re.split(r'[.\-_+]', version)
    result: list[int | str] = []
    for seg in segments:
        m = re.match(r'^(\d+)(.*)', seg)
        if m:
            result.append(int(m.group(1)))
            if m.group(2):
                result.append(m.group(2))
        elif seg:
            result.append(seg)
    return result


def _compare_versions(a: str, b: str) -> int:
    """Returns -1 if a < b, 0 if a == b, 1 if a > b."""
    pa = _parse_version(a)
    pb = _parse_version(b)

    for x, y in zip(pa, pb):
        if isinstance(x, int) and isinstance(y, int):
            if x != y:
                return -1 if x < y else 1
        elif isinstance(x, int):
            return -1
        elif isinstance(y, int):
            return 1
        else:
            if x != y:
                return -1 if x < y else 1

    if len(pa) != len(pb):
        return -1 if len(pa) < len(pb) else 1
    return 0
