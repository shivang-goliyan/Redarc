import pytest

from scanner.cve_matcher import (
    parse_cpe,
    _parse_version,
    _compare_versions,
    _version_in_range,
    match_fingerprint_to_cves,
    create_host_cve_records,
    CVEMatch,
)
from scanner.models import CVE, HostCVE, ServiceFingerprint


class TestParseCPE:
    def test_valid_cpe(self):
        result = parse_cpe('cpe:2.3:a:nginx:nginx:1.24.0:*:*:*:*:*:*:*')
        assert result == ('nginx', 'nginx', '1.24.0')

    def test_wildcard_version(self):
        result = parse_cpe('cpe:2.3:a:apache:http_server:*:*:*:*:*:*:*:*')
        assert result == ('apache', 'http_server', '*')

    def test_none_input(self):
        assert parse_cpe(None) is None

    def test_empty_string(self):
        assert parse_cpe('') is None

    def test_cpe_22_format(self):
        assert parse_cpe('cpe:/a:nginx:nginx:1.24.0') is None

    def test_short_cpe(self):
        assert parse_cpe('cpe:2.3:a') is None


class TestVersionComparison:
    def test_equal(self):
        assert _compare_versions('1.24.0', '1.24.0') == 0

    def test_less_than(self):
        assert _compare_versions('1.23.0', '1.24.0') == -1

    def test_greater_than(self):
        assert _compare_versions('2.0.0', '1.99.0') == 1

    def test_patch_suffix(self):
        assert _compare_versions('9.6p1', '9.6') == 1

    def test_patch_ordering(self):
        assert _compare_versions('9.6p1', '9.6p2') == -1

    def test_different_lengths(self):
        assert _compare_versions('1.0', '1.0.1') == -1

    def test_major_difference(self):
        assert _compare_versions('10.0', '9.99') == 1

    def test_single_segment(self):
        assert _compare_versions('3', '3') == 0
        assert _compare_versions('2', '3') == -1


class TestVersionInRange:
    def test_wildcard_no_range(self):
        entry = {'criteria': 'cpe:2.3:a:nginx:nginx:*:*:*:*:*:*:*:*'}
        assert _version_in_range('1.24.0', entry) is True

    def test_exact_match(self):
        entry = {'criteria': 'cpe:2.3:a:nginx:nginx:1.24.0:*:*:*:*:*:*:*'}
        assert _version_in_range('1.24.0', entry) is True

    def test_exact_mismatch(self):
        entry = {'criteria': 'cpe:2.3:a:nginx:nginx:1.24.0:*:*:*:*:*:*:*'}
        assert _version_in_range('1.25.0', entry) is False

    def test_end_excluding(self):
        entry = {
            'criteria': 'cpe:2.3:a:nginx:nginx:*:*:*:*:*:*:*:*',
            'versionEndExcluding': '1.25.4',
        }
        assert _version_in_range('1.24.0', entry) is True
        assert _version_in_range('1.25.3', entry) is True
        assert _version_in_range('1.25.4', entry) is False
        assert _version_in_range('1.26.0', entry) is False

    def test_start_including(self):
        entry = {
            'criteria': 'cpe:2.3:a:nginx:nginx:*:*:*:*:*:*:*:*',
            'versionStartIncluding': '1.20.0',
            'versionEndExcluding': '1.25.4',
        }
        assert _version_in_range('1.20.0', entry) is True
        assert _version_in_range('1.19.9', entry) is False
        assert _version_in_range('1.24.0', entry) is True

    def test_start_excluding(self):
        entry = {
            'criteria': 'cpe:2.3:a:nginx:nginx:*:*:*:*:*:*:*:*',
            'versionStartExcluding': '1.20.0',
        }
        assert _version_in_range('1.20.0', entry) is False
        assert _version_in_range('1.20.1', entry) is True

    def test_end_including(self):
        entry = {
            'criteria': 'cpe:2.3:a:nginx:nginx:*:*:*:*:*:*:*:*',
            'versionEndIncluding': '1.25.3',
        }
        assert _version_in_range('1.25.3', entry) is True
        assert _version_in_range('1.25.4', entry) is False

    def test_full_range(self):
        entry = {
            'criteria': 'cpe:2.3:a:nginx:nginx:*:*:*:*:*:*:*:*',
            'versionStartIncluding': '1.0.0',
            'versionEndExcluding': '2.0.0',
        }
        assert _version_in_range('1.0.0', entry) is True
        assert _version_in_range('1.99.99', entry) is True
        assert _version_in_range('2.0.0', entry) is False
        assert _version_in_range('0.9.9', entry) is False


@pytest.mark.django_db
class TestMatchFingerprint:
    def test_finds_matching_cve(self, fingerprint, cve):
        matches = match_fingerprint_to_cves(fingerprint)
        assert len(matches) == 1
        assert matches[0].cve.id == 'CVE-2023-44487'
        assert matches[0].confidence == 0.85  # wildcard range match

    def test_no_cpe_string(self, port):
        fp = ServiceFingerprint.objects.create(
            port=port,
            service_name='unknown',
            confidence=0.5,
            probe_type='banner',
            cpe_string=None,
        )
        matches = match_fingerprint_to_cves(fp)
        assert matches == []

    def test_wildcard_version_skipped(self, scan_host):
        from scanner.models import Port
        p = Port.objects.create(
            scan_host=scan_host, port_number=8080, protocol='tcp', state='open',
        )
        fp = ServiceFingerprint.objects.create(
            port=p,
            service_name='nginx',
            confidence=0.6,
            probe_type='banner',
            cpe_string='cpe:2.3:a:nginx:nginx:*:*:*:*:*:*:*:*',
        )
        matches = match_fingerprint_to_cves(fp)
        assert matches == []

    def test_version_out_of_range(self, scan_host):
        from scanner.models import Port
        CVE.objects.create(
            id='CVE-2024-9999',
            description='Old nginx bug',
            cvss_v3_score=5.0,
            severity='MEDIUM',
            cpe_matches=[{
                'criteria': 'cpe:2.3:a:nginx:nginx:*:*:*:*:*:*:*:*',
                'versionEndExcluding': '1.20.0',
            }],
        )
        p = Port.objects.create(
            scan_host=scan_host, port_number=8081, protocol='tcp', state='open',
        )
        fp = ServiceFingerprint.objects.create(
            port=p,
            service_name='nginx',
            service_version='1.24.0',
            confidence=0.95,
            probe_type='http_header',
            cpe_string='cpe:2.3:a:nginx:nginx:1.24.0:*:*:*:*:*:*:*',
        )
        matches = match_fingerprint_to_cves(fp)
        cve_ids = [m.cve.id for m in matches]
        assert 'CVE-2024-9999' not in cve_ids

    def test_exact_version_confidence(self, scan_host):
        CVE.objects.create(
            id='CVE-2024-EXACT',
            description='Exact version bug',
            cvss_v3_score=8.0,
            severity='HIGH',
            cpe_matches=[{
                'criteria': 'cpe:2.3:a:nginx:nginx:1.24.0:*:*:*:*:*:*:*',
            }],
        )
        from scanner.models import Port
        p = Port.objects.create(
            scan_host=scan_host, port_number=8082, protocol='tcp', state='open',
        )
        fp = ServiceFingerprint.objects.create(
            port=p,
            service_name='nginx',
            service_version='1.24.0',
            confidence=0.95,
            probe_type='http_header',
            cpe_string='cpe:2.3:a:nginx:nginx:1.24.0:*:*:*:*:*:*:*',
        )
        matches = match_fingerprint_to_cves(fp)
        exact = [m for m in matches if m.cve.id == 'CVE-2024-EXACT']
        assert len(exact) == 1
        assert exact[0].confidence == 1.0

    def test_sorted_by_cvss(self, scan_host):
        CVE.objects.create(
            id='CVE-2024-LOW',
            description='Low severity',
            cvss_v3_score=3.0,
            severity='LOW',
            cpe_matches=[{'criteria': 'cpe:2.3:a:redis:redis:*:*:*:*:*:*:*:*'}],
        )
        CVE.objects.create(
            id='CVE-2024-HIGH',
            description='High severity',
            cvss_v3_score=9.0,
            severity='CRITICAL',
            cpe_matches=[{'criteria': 'cpe:2.3:a:redis:redis:*:*:*:*:*:*:*:*'}],
        )
        from scanner.models import Port
        p = Port.objects.create(
            scan_host=scan_host, port_number=6379, protocol='tcp', state='open',
        )
        fp = ServiceFingerprint.objects.create(
            port=p,
            service_name='redis',
            service_version='7.2.4',
            confidence=0.95,
            probe_type='banner',
            cpe_string='cpe:2.3:a:redis:redis:7.2.4:*:*:*:*:*:*:*',
        )
        matches = match_fingerprint_to_cves(fp)
        assert len(matches) == 2
        assert matches[0].cve.id == 'CVE-2024-HIGH'


@pytest.mark.django_db
class TestCreateHostCVERecords:
    def test_creates_records(self, fingerprint, cve):
        created = create_host_cve_records(fingerprint)
        assert created == 1
        assert HostCVE.objects.filter(fingerprint=fingerprint).count() == 1

    def test_idempotent(self, fingerprint, cve):
        create_host_cve_records(fingerprint)
        created = create_host_cve_records(fingerprint)
        assert created == 0
        assert HostCVE.objects.filter(fingerprint=fingerprint).count() == 1

    def test_updates_confidence(self, fingerprint, cve):
        HostCVE.objects.create(fingerprint=fingerprint, cve=cve, match_confidence=0.5)
        create_host_cve_records(fingerprint)
        hc = HostCVE.objects.get(fingerprint=fingerprint, cve=cve)
        assert hc.match_confidence == 0.85  # updated from range match
