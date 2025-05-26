import uuid
from unittest.mock import patch

import pytest
from django.utils import timezone

from scanner.models import (
    ScanTarget, Scan, Host, ScanHost, Port,
    ServiceFingerprint, CVE, HostCVE, RiskScore,
)


@pytest.mark.django_db
class TestScanCompare:
    def test_missing_params(self, auth_client):
        resp = auth_client.get('/api/v1/scans/compare/')
        assert resp.status_code == 400

    def test_incomplete_scan(self, auth_client, scan_target):
        a = Scan.objects.create(
            target=scan_target, status='completed',
            started_at=timezone.now(), completed_at=timezone.now(),
        )
        b = Scan.objects.create(target=scan_target, status='running')
        resp = auth_client.get('/api/v1/scans/compare/', {
            'scan_a': str(a.id), 'scan_b': str(b.id),
        })
        assert resp.status_code == 400

    def test_different_targets(self, auth_client, user, scan_target):
        other = ScanTarget.objects.create(
            owner=user, name='Other net', target='10.0.0.0/24',
        )
        a = Scan.objects.create(
            target=scan_target, status='completed',
            started_at=timezone.now(), completed_at=timezone.now(),
        )
        b = Scan.objects.create(
            target=other, status='completed',
            started_at=timezone.now(), completed_at=timezone.now(),
        )
        resp = auth_client.get('/api/v1/scans/compare/', {
            'scan_a': str(a.id), 'scan_b': str(b.id),
        })
        assert resp.status_code == 400

    def test_not_found(self, auth_client):
        resp = auth_client.get('/api/v1/scans/compare/', {
            'scan_a': str(uuid.uuid4()), 'scan_b': str(uuid.uuid4()),
        })
        assert resp.status_code == 404

    def test_basic_port_diff(self, auth_client, scan_target, host):
        a = Scan.objects.create(
            target=scan_target, name='A', status='completed',
            started_at=timezone.now(), completed_at=timezone.now(),
        )
        b = Scan.objects.create(
            target=scan_target, name='B', status='completed',
            started_at=timezone.now(), completed_at=timezone.now(),
        )
        sha = ScanHost.objects.create(scan=a, host=host, is_up=True)
        shb = ScanHost.objects.create(scan=b, host=host, is_up=True)

        Port.objects.create(scan_host=sha, port_number=80, protocol='tcp', state='open')
        Port.objects.create(scan_host=shb, port_number=80, protocol='tcp', state='open')
        Port.objects.create(scan_host=shb, port_number=443, protocol='tcp', state='open')

        resp = auth_client.get('/api/v1/scans/compare/', {
            'scan_a': str(a.id), 'scan_b': str(b.id),
        })
        assert resp.status_code == 200
        assert resp.data['summary']['ports_opened'] == 1
        assert resp.data['summary']['hosts_added'] == 0

    def test_host_added(self, auth_client, scan_target):
        h1 = Host.objects.create(ip_address='10.0.0.1')
        h2 = Host.objects.create(ip_address='10.0.0.2')
        a = Scan.objects.create(
            target=scan_target, status='completed',
            started_at=timezone.now(), completed_at=timezone.now(),
        )
        b = Scan.objects.create(
            target=scan_target, status='completed',
            started_at=timezone.now(), completed_at=timezone.now(),
        )
        ScanHost.objects.create(scan=a, host=h1, is_up=True)
        ScanHost.objects.create(scan=b, host=h1, is_up=True)
        ScanHost.objects.create(scan=b, host=h2, is_up=True)

        resp = auth_client.get('/api/v1/scans/compare/', {
            'scan_a': str(a.id), 'scan_b': str(b.id),
        })
        assert resp.data['summary']['hosts_added'] == 1
        assert resp.data['hosts_added'][0]['ip_address'] == '10.0.0.2'

    def test_host_removed(self, auth_client, scan_target):
        h1 = Host.objects.create(ip_address='10.0.0.3')
        h2 = Host.objects.create(ip_address='10.0.0.4')
        a = Scan.objects.create(
            target=scan_target, status='completed',
            started_at=timezone.now(), completed_at=timezone.now(),
        )
        b = Scan.objects.create(
            target=scan_target, status='completed',
            started_at=timezone.now(), completed_at=timezone.now(),
        )
        ScanHost.objects.create(scan=a, host=h1, is_up=True)
        ScanHost.objects.create(scan=a, host=h2, is_up=True)
        ScanHost.objects.create(scan=b, host=h1, is_up=True)

        resp = auth_client.get('/api/v1/scans/compare/', {
            'scan_a': str(a.id), 'scan_b': str(b.id),
        })
        assert resp.data['summary']['hosts_removed'] == 1
        assert resp.data['hosts_removed'][0]['ip_address'] == '10.0.0.4'

    def test_version_change(self, auth_client, scan_target):
        h = Host.objects.create(ip_address='10.0.0.5')
        a = Scan.objects.create(
            target=scan_target, status='completed',
            started_at=timezone.now(), completed_at=timezone.now(),
        )
        b = Scan.objects.create(
            target=scan_target, status='completed',
            started_at=timezone.now(), completed_at=timezone.now(),
        )
        sha = ScanHost.objects.create(scan=a, host=h, is_up=True)
        shb = ScanHost.objects.create(scan=b, host=h, is_up=True)

        pa = Port.objects.create(scan_host=sha, port_number=80, protocol='tcp', state='open')
        pb = Port.objects.create(scan_host=shb, port_number=80, protocol='tcp', state='open')
        ServiceFingerprint.objects.create(
            port=pa, service_name='nginx', service_version='1.23.0',
            confidence=0.9, probe_type='banner',
        )
        ServiceFingerprint.objects.create(
            port=pb, service_name='nginx', service_version='1.24.0',
            confidence=0.9, probe_type='banner',
        )

        resp = auth_client.get('/api/v1/scans/compare/', {
            'scan_a': str(a.id), 'scan_b': str(b.id),
        })
        assert len(resp.data['changes']) == 1
        vc = resp.data['changes'][0]['version_changes']
        assert len(vc) == 1
        assert vc[0]['old_version'] == '1.23.0'
        assert vc[0]['new_version'] == '1.24.0'

    def test_cve_diff(self, auth_client, scan_target):
        h = Host.objects.create(ip_address='10.0.0.6')
        cve_old = CVE.objects.create(
            id='CVE-2023-0001', description='Old vuln',
            cvss_v3_score=7.0, severity='HIGH',
        )
        cve_new = CVE.objects.create(
            id='CVE-2023-0002', description='New vuln',
            cvss_v3_score=9.0, severity='CRITICAL',
        )
        a = Scan.objects.create(
            target=scan_target, status='completed',
            started_at=timezone.now(), completed_at=timezone.now(),
        )
        b = Scan.objects.create(
            target=scan_target, status='completed',
            started_at=timezone.now(), completed_at=timezone.now(),
        )
        sha = ScanHost.objects.create(scan=a, host=h, is_up=True)
        shb = ScanHost.objects.create(scan=b, host=h, is_up=True)

        pa = Port.objects.create(scan_host=sha, port_number=80, protocol='tcp', state='open')
        pb = Port.objects.create(scan_host=shb, port_number=80, protocol='tcp', state='open')
        fpa = ServiceFingerprint.objects.create(
            port=pa, service_name='nginx', service_version='1.24.0',
            confidence=0.9, probe_type='banner',
        )
        fpb = ServiceFingerprint.objects.create(
            port=pb, service_name='nginx', service_version='1.24.0',
            confidence=0.9, probe_type='banner',
        )
        HostCVE.objects.create(fingerprint=fpa, cve=cve_old)
        HostCVE.objects.create(fingerprint=fpb, cve=cve_new)

        resp = auth_client.get('/api/v1/scans/compare/', {
            'scan_a': str(a.id), 'scan_b': str(b.id),
        })
        ch = resp.data['changes'][0]
        assert 'CVE-2023-0002' in ch['new_cves']
        assert 'CVE-2023-0001' in ch['resolved_cves']

    def test_no_changes(self, auth_client, scan_target, host):
        a = Scan.objects.create(
            target=scan_target, status='completed',
            started_at=timezone.now(), completed_at=timezone.now(),
        )
        b = Scan.objects.create(
            target=scan_target, status='completed',
            started_at=timezone.now(), completed_at=timezone.now(),
        )
        ScanHost.objects.create(scan=a, host=host, is_up=True)
        ScanHost.objects.create(scan=b, host=host, is_up=True)

        resp = auth_client.get('/api/v1/scans/compare/', {
            'scan_a': str(a.id), 'scan_b': str(b.id),
        })
        assert resp.status_code == 200
        assert resp.data['summary']['ports_opened'] == 0
        assert len(resp.data['changes']) == 0

    def test_risk_delta(self, auth_client, scan_target):
        h = Host.objects.create(ip_address='10.0.0.7')
        a = Scan.objects.create(
            target=scan_target, status='completed',
            started_at=timezone.now(), completed_at=timezone.now(),
        )
        b = Scan.objects.create(
            target=scan_target, status='completed',
            started_at=timezone.now(), completed_at=timezone.now(),
        )
        ScanHost.objects.create(scan=a, host=h, is_up=True)
        ScanHost.objects.create(scan=b, host=h, is_up=True)

        RiskScore.objects.create(
            host=h, scan=a, score=40.0,
            p_exploitable=0.5, p_impact=0.5, factors={},
            scored_at=timezone.now(),
        )
        RiskScore.objects.create(
            host=h, scan=b, score=70.0,
            p_exploitable=0.8, p_impact=0.7, factors={},
            scored_at=timezone.now(),
        )

        resp = auth_client.get('/api/v1/scans/compare/', {
            'scan_a': str(a.id), 'scan_b': str(b.id),
        })
        assert resp.data['summary']['risk_delta'] == 30.0

    def test_owner_scoped(self, auth_client, other_user):
        t = ScanTarget.objects.create(
            owner=other_user, name='Their net', target='10.0.0.0/8',
        )
        a = Scan.objects.create(
            target=t, status='completed',
            started_at=timezone.now(), completed_at=timezone.now(),
        )
        b = Scan.objects.create(
            target=t, status='completed',
            started_at=timezone.now(), completed_at=timezone.now(),
        )
        resp = auth_client.get('/api/v1/scans/compare/', {
            'scan_a': str(a.id), 'scan_b': str(b.id),
        })
        assert resp.status_code == 404


@pytest.mark.django_db
class TestDashboardSummary:
    def test_summary(self, auth_client, scan, scan_host, risk_score):
        resp = auth_client.get('/api/v1/dashboard/summary/')
        assert resp.status_code == 200
        assert resp.data['total_hosts'] == 1
        assert resp.data['total_scans'] == 1
        assert resp.data['avg_risk_score'] == 72.5
        assert 'risk_distribution' in resp.data

    def test_empty(self, auth_client, user):
        resp = auth_client.get('/api/v1/dashboard/summary/')
        assert resp.status_code == 200
        assert resp.data['total_hosts'] == 0
        assert resp.data['total_scans'] == 0
        assert resp.data['total_cves'] == 0
        assert resp.data['avg_risk_score'] == 0.0

    def test_risk_buckets(self, auth_client, scan_target):
        s = Scan.objects.create(
            target=scan_target, status='completed',
            started_at=timezone.now(), completed_at=timezone.now(),
        )
        for i, score_val in enumerate([10, 30, 60, 90]):
            h = Host.objects.create(ip_address=f'10.0.1.{i + 1}')
            ScanHost.objects.create(scan=s, host=h, is_up=True)
            RiskScore.objects.create(
                host=h, scan=s, score=score_val,
                p_exploitable=0.5, p_impact=0.5, factors={},
                scored_at=timezone.now(),
            )

        resp = auth_client.get('/api/v1/dashboard/summary/')
        dist = resp.data['risk_distribution']
        assert dist['low'] == 1
        assert dist['medium'] == 1
        assert dist['high'] == 1
        assert dist['critical'] == 1

    def test_cve_count(self, auth_client, scan, scan_host, port, fingerprint, cve, host_cve):
        resp = auth_client.get('/api/v1/dashboard/summary/')
        assert resp.data['total_cves'] == 1

    def test_unauth(self, api_client):
        resp = api_client.get('/api/v1/dashboard/summary/')
        assert resp.status_code == 401


@pytest.mark.django_db
class TestDashboardTopHosts:
    def test_returns_hosts(self, auth_client, scan, scan_host, risk_score):
        resp = auth_client.get('/api/v1/dashboard/top-hosts/')
        assert resp.status_code == 200
        assert len(resp.data) == 1
        assert resp.data[0]['risk_score'] == 72.5
        assert resp.data[0]['ip_address'] == '192.168.1.10'

    def test_ordering(self, auth_client, scan_target):
        s = Scan.objects.create(
            target=scan_target, status='completed',
            started_at=timezone.now(), completed_at=timezone.now(),
        )
        h1 = Host.objects.create(ip_address='10.0.2.1')
        h2 = Host.objects.create(ip_address='10.0.2.2')
        ScanHost.objects.create(scan=s, host=h1, is_up=True)
        ScanHost.objects.create(scan=s, host=h2, is_up=True)
        RiskScore.objects.create(
            host=h1, scan=s, score=30, p_exploitable=0.3,
            p_impact=0.3, factors={}, scored_at=timezone.now(),
        )
        RiskScore.objects.create(
            host=h2, scan=s, score=90, p_exploitable=0.9,
            p_impact=0.9, factors={}, scored_at=timezone.now(),
        )

        resp = auth_client.get('/api/v1/dashboard/top-hosts/')
        assert resp.data[0]['risk_score'] == 90.0
        assert resp.data[1]['risk_score'] == 30.0

    def test_with_cve(self, auth_client, scan, scan_host, port, fingerprint, cve, host_cve, risk_score):
        resp = auth_client.get('/api/v1/dashboard/top-hosts/')
        assert resp.data[0]['top_cve'] is not None
        assert resp.data[0]['top_cve']['id'] == 'CVE-2023-44487'
        assert resp.data[0]['open_port_count'] == 1

    def test_limit(self, auth_client, scan_target):
        s = Scan.objects.create(
            target=scan_target, status='completed',
            started_at=timezone.now(), completed_at=timezone.now(),
        )
        for i in range(5):
            h = Host.objects.create(ip_address=f'10.0.3.{i + 1}')
            ScanHost.objects.create(scan=s, host=h, is_up=True)
            RiskScore.objects.create(
                host=h, scan=s, score=50 + i * 10,
                p_exploitable=0.5, p_impact=0.5, factors={},
                scored_at=timezone.now(),
            )

        resp = auth_client.get('/api/v1/dashboard/top-hosts/', {'limit': 3})
        assert len(resp.data) == 3

    def test_empty(self, auth_client, user):
        resp = auth_client.get('/api/v1/dashboard/top-hosts/')
        assert resp.status_code == 200
        assert resp.data == []


@pytest.mark.django_db
class TestDashboardRiskTrend:
    @patch('scanner.views.connection')
    def test_trend(self, mock_conn, auth_client):
        mock_cursor = mock_conn.cursor.return_value.__enter__.return_value
        mock_cursor.fetchall.return_value = [
            (timezone.now(), 72.5, 85.0, 3),
        ]
        resp = auth_client.get('/api/v1/dashboard/risk-trend/')
        assert resp.status_code == 200
        assert len(resp.data) == 1
        assert resp.data[0]['avg_score'] == 72.5
        assert resp.data[0]['host_count'] == 3

    @patch('scanner.views.connection')
    def test_custom_params(self, mock_conn, auth_client):
        mock_cursor = mock_conn.cursor.return_value.__enter__.return_value
        mock_cursor.fetchall.return_value = []
        resp = auth_client.get('/api/v1/dashboard/risk-trend/', {
            'days': 7, 'bucket': '1 hour',
        })
        assert resp.status_code == 200

    @patch('scanner.views.connection')
    def test_invalid_bucket(self, mock_conn, auth_client):
        mock_cursor = mock_conn.cursor.return_value.__enter__.return_value
        mock_cursor.fetchall.return_value = []
        resp = auth_client.get('/api/v1/dashboard/risk-trend/', {
            'bucket': 'DROP TABLE',
        })
        assert resp.status_code == 200


@pytest.mark.django_db
class TestHostRiskHistory:
    @patch('scanner.views.connection')
    def test_history(self, mock_conn, auth_client, host):
        mock_cursor = mock_conn.cursor.return_value.__enter__.return_value
        mock_cursor.fetchall.return_value = [
            (timezone.now(), 72.5, 80.0, 65.0),
        ]
        resp = auth_client.get(f'/api/v1/hosts/{host.id}/risk-history/')
        assert resp.status_code == 200
        assert len(resp.data) == 1
        assert resp.data[0]['avg_score'] == 72.5
        assert resp.data[0]['max_score'] == 80.0
        assert resp.data[0]['min_score'] == 65.0

    @patch('scanner.views.connection')
    def test_custom_days(self, mock_conn, auth_client, host):
        mock_cursor = mock_conn.cursor.return_value.__enter__.return_value
        mock_cursor.fetchall.return_value = []
        resp = auth_client.get(f'/api/v1/hosts/{host.id}/risk-history/', {'days': 7})
        assert resp.status_code == 200

    @patch('scanner.views.connection')
    def test_empty(self, mock_conn, auth_client, host):
        mock_cursor = mock_conn.cursor.return_value.__enter__.return_value
        mock_cursor.fetchall.return_value = []
        resp = auth_client.get(f'/api/v1/hosts/{host.id}/risk-history/')
        assert resp.status_code == 200
        assert resp.data == []
