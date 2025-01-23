import pytest
from scanner.models import ScanTarget


@pytest.mark.django_db
class TestScanTargetAPI:
    def test_create_target(self, auth_client):
        resp = auth_client.post('/api/v1/scanner/targets/', {
            'name': 'Local net',
            'target': '192.168.1.0/24',
        })
        assert resp.status_code == 201
        assert resp.data['name'] == 'Local net'

    def test_list_targets(self, auth_client, user):
        ScanTarget.objects.create(
            owner=user, name='Test', target='10.0.0.1',
        )
        resp = auth_client.get('/api/v1/scanner/targets/')
        assert resp.status_code == 200
        assert len(resp.data['results']) == 1

    def test_unauth_blocked(self, api_client):
        resp = api_client.get('/api/v1/scanner/targets/')
        assert resp.status_code == 401
