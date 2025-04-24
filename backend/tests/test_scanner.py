from unittest.mock import patch

import pytest
from django.contrib.auth import get_user_model
from scanner.models import ScanTarget, Scan

User = get_user_model()


@pytest.mark.django_db
class TestAuth:
    def test_obtain_jwt(self, api_client, user):
        resp = api_client.post('/api/v1/auth/token/', {
            'username': 'testuser',
            'password': 'testpass123',
        })
        assert resp.status_code == 200
        assert 'access' in resp.data
        assert 'refresh' in resp.data

    def test_refresh_jwt(self, api_client, user):
        resp = api_client.post('/api/v1/auth/token/', {
            'username': 'testuser',
            'password': 'testpass123',
        })
        refresh = resp.data['refresh']
        resp = api_client.post('/api/v1/auth/token/refresh/', {
            'refresh': refresh,
        })
        assert resp.status_code == 200
        assert 'access' in resp.data

    def test_jwt_auth_works(self, api_client, user):
        resp = api_client.post('/api/v1/auth/token/', {
            'username': 'testuser',
            'password': 'testpass123',
        })
        token = resp.data['access']
        api_client.credentials(HTTP_AUTHORIZATION=f'Bearer {token}')
        resp = api_client.get('/api/v1/targets/')
        assert resp.status_code == 200

    def test_unauth_blocked(self, api_client):
        resp = api_client.get('/api/v1/targets/')
        assert resp.status_code == 401

    def test_unauth_error_format(self, api_client):
        resp = api_client.get('/api/v1/targets/')
        assert 'error' in resp.data
        assert 'code' in resp.data['error']
        assert 'message' in resp.data['error']


@pytest.mark.django_db
class TestScanTargetAPI:
    def test_create_target(self, auth_client):
        resp = auth_client.post('/api/v1/targets/', {
            'name': 'Local net',
            'target': '192.168.1.0/24',
        })
        assert resp.status_code == 201
        assert resp.data['name'] == 'Local net'

    def test_create_target_ip(self, auth_client):
        resp = auth_client.post('/api/v1/targets/', {
            'name': 'Single host',
            'target': '10.0.0.1',
        })
        assert resp.status_code == 201

    def test_create_target_hostname(self, auth_client):
        resp = auth_client.post('/api/v1/targets/', {
            'name': 'Web server',
            'target': 'web01.example.com',
        })
        assert resp.status_code == 201

    def test_create_target_invalid(self, auth_client):
        resp = auth_client.post('/api/v1/targets/', {
            'name': 'Bad target',
            'target': 'not a valid target!!!',
        })
        assert resp.status_code == 400
        assert 'error' in resp.data

    def test_list_targets(self, auth_client, scan_target):
        resp = auth_client.get('/api/v1/targets/')
        assert resp.status_code == 200
        assert len(resp.data['results']) == 1
        assert resp.data['results'][0]['name'] == 'Office Network'

    def test_list_search(self, auth_client, scan_target):
        resp = auth_client.get('/api/v1/targets/', {'search': 'Office'})
        assert len(resp.data['results']) == 1
        resp = auth_client.get('/api/v1/targets/', {'search': 'nonexistent'})
        assert len(resp.data['results']) == 0

    def test_detail_with_scans(self, auth_client, scan_target, scan):
        resp = auth_client.get(f'/api/v1/targets/{scan_target.id}/')
        assert resp.status_code == 200
        assert 'recent_scans' in resp.data
        assert len(resp.data['recent_scans']) == 1

    def test_delete_target(self, auth_client, scan_target):
        resp = auth_client.delete(f'/api/v1/targets/{scan_target.id}/')
        assert resp.status_code == 204
        assert not ScanTarget.objects.filter(id=scan_target.id).exists()

    def test_cascade_delete(self, auth_client, scan_target, scan):
        target_id = scan_target.id
        auth_client.delete(f'/api/v1/targets/{target_id}/')
        assert not Scan.objects.filter(target_id=target_id).exists()

    def test_owner_isolation(self, auth_client, other_user):
        ScanTarget.objects.create(
            owner=other_user, name='Their net', target='10.0.0.0/8',
        )
        resp = auth_client.get('/api/v1/targets/')
        assert len(resp.data['results']) == 0

    def test_no_put(self, auth_client, scan_target):
        resp = auth_client.put(f'/api/v1/targets/{scan_target.id}/', {
            'name': 'Updated',
            'target': '10.0.0.0/8',
        })
        assert resp.status_code == 405


@pytest.mark.django_db
class TestScanAPI:
    def test_list_scans(self, auth_client, scan):
        resp = auth_client.get('/api/v1/scans/')
        assert resp.status_code == 200
        assert len(resp.data['results']) == 1
        assert resp.data['results'][0]['status'] == 'completed'

    def test_filter_by_status(self, auth_client, scan):
        resp = auth_client.get('/api/v1/scans/', {'status': 'completed'})
        assert len(resp.data['results']) == 1
        resp = auth_client.get('/api/v1/scans/', {'status': 'pending'})
        assert len(resp.data['results']) == 0

    def test_filter_by_target(self, auth_client, scan, scan_target):
        resp = auth_client.get('/api/v1/scans/', {'target': str(scan_target.id)})
        assert len(resp.data['results']) == 1

    def test_detail_with_hosts(self, auth_client, scan, scan_host):
        resp = auth_client.get(f'/api/v1/scans/{scan.id}/')
        assert resp.status_code == 200
        assert 'hosts' in resp.data
        assert len(resp.data['hosts']) == 1
        assert resp.data['hosts'][0]['ip_address'] == '192.168.1.10'

    @patch('scanner.tasks.run_scan_pipeline.delay')
    def test_create_scan(self, mock_pipeline, auth_client, scan_target):
        resp = auth_client.post('/api/v1/scans/', {
            'target': str(scan_target.id),
            'name': 'New scan',
        })
        assert resp.status_code == 201
        assert resp.data['status'] == 'pending'
        assert resp.data['ws_channel'].startswith('scan.')
        mock_pipeline.assert_called_once()

    @patch('scanner.tasks.run_scan_pipeline.delay')
    def test_create_no_name(self, mock_pipeline, auth_client, scan_target):
        resp = auth_client.post('/api/v1/scans/', {
            'target': str(scan_target.id),
        })
        assert resp.status_code == 201

    @patch('scanner.tasks.run_scan_pipeline.delay')
    def test_reject_duplicate(self, mock_pipeline, auth_client, scan_target):
        Scan.objects.create(target=scan_target, status='running')
        resp = auth_client.post('/api/v1/scans/', {
            'target': str(scan_target.id),
        })
        assert resp.status_code == 409

    def test_create_other_target(self, auth_client, other_user):
        target = ScanTarget.objects.create(
            owner=other_user, name='Their net', target='10.0.0.0/8',
        )
        resp = auth_client.post('/api/v1/scans/', {
            'target': str(target.id),
        })
        assert resp.status_code == 404

    def test_progress_endpoint(self, auth_client, scan):
        resp = auth_client.get(f'/api/v1/scans/{scan.id}/progress/')
        assert resp.status_code == 200
        assert 'phase' in resp.data
        assert 'pct' in resp.data

    def test_owner_scoped(self, auth_client, other_user):
        other_target = ScanTarget.objects.create(
            owner=other_user, name='Their net', target='10.0.0.0/8',
        )
        Scan.objects.create(target=other_target, status='completed')
        resp = auth_client.get('/api/v1/scans/')
        assert len(resp.data['results']) == 0


@pytest.mark.django_db
class TestHostAPI:
    def test_detail(self, auth_client, host, risk_score):
        resp = auth_client.get(f'/api/v1/hosts/{host.id}/')
        assert resp.status_code == 200
        assert resp.data['ip_address'] == '192.168.1.10'
        assert resp.data['latest_risk_score'] is not None
        assert resp.data['latest_risk_score']['score'] == 72.5

    def test_detail_no_risk(self, auth_client, host):
        resp = auth_client.get(f'/api/v1/hosts/{host.id}/')
        assert resp.status_code == 200
        assert resp.data['latest_risk_score'] is None

    def test_patch_exposure(self, auth_client, host):
        resp = auth_client.patch(
            f'/api/v1/hosts/{host.id}/',
            {'exposure': 'internet'},
            format='json',
        )
        assert resp.status_code == 200
        host.refresh_from_db()
        assert host.exposure == 'internet'

    def test_patch_sensitivity(self, auth_client, host):
        resp = auth_client.patch(
            f'/api/v1/hosts/{host.id}/',
            {'data_sensitivity': 0.9},
            format='json',
        )
        assert resp.status_code == 200
        host.refresh_from_db()
        assert host.data_sensitivity == 0.9

    def test_ports_endpoint(self, auth_client, host, scan_host, port, fingerprint):
        resp = auth_client.get(f'/api/v1/hosts/{host.id}/ports/')
        assert resp.status_code == 200
        assert len(resp.data) == 1
        assert resp.data[0]['port_number'] == 80
        assert resp.data[0]['fingerprint']['service_name'] == 'nginx'

    def test_ports_with_scan_id(self, auth_client, host, scan, scan_host, port):
        resp = auth_client.get(
            f'/api/v1/hosts/{host.id}/ports/',
            {'scan_id': str(scan.id)},
        )
        assert resp.status_code == 200
        assert len(resp.data) == 1

    def test_ports_empty(self, auth_client, host):
        resp = auth_client.get(f'/api/v1/hosts/{host.id}/ports/')
        assert resp.status_code == 200
        assert resp.data == []

    def test_cves_endpoint(self, auth_client, host, scan_host, port, fingerprint, host_cve):
        resp = auth_client.get(f'/api/v1/hosts/{host.id}/cves/')
        assert resp.status_code == 200
        assert len(resp.data) == 1
        assert resp.data[0]['cve']['id'] == 'CVE-2023-44487'
        assert resp.data[0]['port_number'] == 80

    def test_cves_empty(self, auth_client, host):
        resp = auth_client.get(f'/api/v1/hosts/{host.id}/cves/')
        assert resp.status_code == 200
        assert resp.data == []
