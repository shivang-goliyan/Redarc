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
