import logging
import re
from dataclasses import dataclass

from django.db.models import Q, TextField
from django.db.models.functions import Cast

from .models import CVE, HostCVE, ServiceFingerprint

logger = logging.getLogger(__name__)

# nmap and NVD sometimes disagree on vendor names
VENDOR_ALIASES: dict[str, list[str]] = {
    'nginx': ['f5'],
    'apache': ['apache_software_foundation'],
    'f5': ['nginx'],
}


@dataclass
class CVEMatch:
    cve: CVE
    confidence: float


def parse_cpe(cpe_string: str | None) -> tuple[str, str, str] | None:
    """Extract (vendor, product, version) from CPE 2.3 or 2.2 strings."""
    if not cpe_string:
        return None
    parts = cpe_string.split(':')

    # CPE 2.3: cpe:2.3:a:vendor:product:version:...
    if len(parts) >= 6 and parts[0] == 'cpe' and parts[1] == '2.3':
        return parts[3], parts[4], parts[5]

    # CPE 2.2: cpe:/a:vendor:product:version or cpe:/a:vendor:product
    if len(parts) >= 4 and parts[0] == 'cpe' and parts[1].startswith('/'):
        vendor = parts[2]
        product = parts[3] if len(parts) > 3 else '*'
        version = parts[4] if len(parts) > 4 else '*'
        return vendor, product, version

    return None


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


def _version_in_range(version: str, match_entry: dict) -> bool:
    """Check if version falls within the range described by a CPE match entry."""
    criteria = match_entry.get('criteria', '')
    cpe_parts = criteria.split(':')
    cpe_version = cpe_parts[5] if len(cpe_parts) > 5 else '*'

    has_range = any(
        k in match_entry for k in (
            'versionStartIncluding', 'versionStartExcluding',
            'versionEndIncluding', 'versionEndExcluding',
        )
    )

    if cpe_version not in ('*', '-', ''):
        if not has_range:
            return _compare_versions(version, cpe_version) == 0
    elif not has_range:
        # wildcard, no range constraints → all versions affected
        return True

    start_inc = match_entry.get('versionStartIncluding')
    start_exc = match_entry.get('versionStartExcluding')
    end_inc = match_entry.get('versionEndIncluding')
    end_exc = match_entry.get('versionEndExcluding')

    if start_inc and _compare_versions(version, start_inc) < 0:
        return False
    if start_exc and _compare_versions(version, start_exc) <= 0:
        return False
    if end_inc and _compare_versions(version, end_inc) > 0:
        return False
    if end_exc and _compare_versions(version, end_exc) >= 0:
        return False

    return True


def match_fingerprint_to_cves(fingerprint: ServiceFingerprint) -> list[CVEMatch]:
    """Find CVEs matching a fingerprint's CPE string."""
    parsed = parse_cpe(fingerprint.cpe_string)
    if not parsed:
        return []

    vendor, product, version = parsed
    if version in ('*', '-', ''):
        return []

    # build search queries for all known vendor aliases
    all_vendors = [vendor] + VENDOR_ALIASES.get(vendor, [])

    q = Q()
    vendor_product_variants = []
    for v in all_vendors:
        q |= Q(_cpe_text__contains=f'cpe:2.3:a:{v}:{product}:')
        q |= Q(_cpe_text__contains=f'cpe:/a:{v}:{product}')
        vendor_product_variants.append(f'{v}:{product}')

    candidates = CVE.objects.annotate(
        _cpe_text=Cast('cpe_matches', TextField()),
    ).filter(q)

    matches: list[CVEMatch] = []

    for cve in candidates:
        best_conf = 0.0
        hit = False

        for entry in cve.cpe_matches:
            # seed data stores plain strings like "cpe:/a:openbsd:openssh"
            if isinstance(entry, str):
                entry_lower = entry.lower()
                if any(vp in entry_lower for vp in vendor_product_variants):
                    hit = True
                    best_conf = max(best_conf, 0.85)
                continue

            # NVD-style dicts with criteria + version ranges
            crit = entry.get('criteria', '')
            crit_matches = any(
                crit.startswith(f'cpe:2.3:a:{v}:{product}:') for v in all_vendors
            )
            if not crit_matches:
                continue

            if not _version_in_range(version, entry):
                continue

            hit = True
            crit_parts = crit.split(':')
            crit_ver = crit_parts[5] if len(crit_parts) > 5 else '*'

            if crit_ver == version:
                best_conf = max(best_conf, 1.0)
            elif crit_ver in ('*', '-', ''):
                best_conf = max(best_conf, 0.85)
            else:
                best_conf = max(best_conf, 0.7)

        if hit:
            matches.append(CVEMatch(cve=cve, confidence=best_conf))

    matches.sort(key=lambda m: (m.cve.cvss_v3_score or 0), reverse=True)
    return matches


def create_host_cve_records(fingerprint: ServiceFingerprint) -> int:
    """Run CVE matching for a fingerprint and create HostCVE records."""
    matches = match_fingerprint_to_cves(fingerprint)
    created = 0

    for m in matches:
        _, was_created = HostCVE.objects.update_or_create(
            fingerprint=fingerprint,
            cve=m.cve,
            defaults={'match_confidence': m.confidence},
        )
        if was_created:
            created += 1

    return created
