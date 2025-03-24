import pytest
from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.test import APIClient

from scanner.models import (
    ScanTarget, Scan, Host, ScanHost, Port,
    ServiceFingerprint, CVE, HostCVE, RiskScore,
)

User = get_user_model()


@pytest.fixture
def user(db):
    return User.objects.create_user(
        username='testuser',
        email='test@redarc.local',
        password='testpass123',
    )


@pytest.fixture
def other_user(db):
    return User.objects.create_user(
        username='otheruser',
        email='other@redarc.local',
        password='testpass123',
    )


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def auth_client(api_client, user):
    api_client.force_authenticate(user=user)
    return api_client


@pytest.fixture
def scan_target(user):
    return ScanTarget.objects.create(
        owner=user,
        name='Office Network',
        target='192.168.1.0/24',
        port_range='1-1000',
    )


@pytest.fixture
def scan(scan_target):
    return Scan.objects.create(
        target=scan_target,
        name='Initial scan',
        status=Scan.Status.COMPLETED,
        host_count=1,
        port_count=2,
        started_at=timezone.now(),
        completed_at=timezone.now(),
    )


@pytest.fixture
def host():
    return Host.objects.create(
        ip_address='192.168.1.10',
        hostname='web01.internal',
        os_guess='Linux 5.x',
        exposure=Host.Exposure.INTERNAL,
    )


@pytest.fixture
def scan_host(scan, host):
    return ScanHost.objects.create(scan=scan, host=host, is_up=True)


@pytest.fixture
def port(scan_host):
    return Port.objects.create(
        scan_host=scan_host,
        port_number=80,
        protocol='tcp',
        state='open',
        nmap_service='http',
    )


@pytest.fixture
def fingerprint(port):
    return ServiceFingerprint.objects.create(
        port=port,
        service_name='nginx',
        service_version='1.24.0',
        confidence=0.95,
        probe_type='banner',
        cpe_string='cpe:2.3:a:nginx:nginx:1.24.0:*:*:*:*:*:*:*',
    )


@pytest.fixture
def cve():
    return CVE.objects.create(
        id='CVE-2023-44487',
        description='HTTP/2 rapid reset attack',
        cvss_v3_score=7.5,
        severity='HIGH',
        exploit_available=True,
        patch_available=True,
        cpe_matches=[{
            'criteria': 'cpe:2.3:a:nginx:nginx:*:*:*:*:*:*:*:*',
            'versionEndExcluding': '1.25.3',
        }],
        published_at=timezone.now(),
    )


@pytest.fixture
def host_cve(fingerprint, cve):
    return HostCVE.objects.create(
        fingerprint=fingerprint,
        cve=cve,
        match_confidence=0.9,
    )


@pytest.fixture
def risk_score(host, scan):
    return RiskScore.objects.create(
        host=host,
        scan=scan,
        score=72.5,
        p_exploitable=0.8,
        p_impact=0.6,
        factors={'cvss_max': 7.5, 'open_ports': 2},
        scored_at=timezone.now(),
    )
