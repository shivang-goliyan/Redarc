from unittest.mock import patch, MagicMock

import pytest
import nmap

from scanner.nmap_wrapper import (
    NmapScanner, PortResult, HostResult,
    NmapNotFound, ScanTimeout, InvalidTarget, ScanError,
)
from scanner.models import Scan, Host, ScanHost, Port


def _mock_discovery_result(hosts: dict) -> MagicMock:
    nm = MagicMock()
    nm.all_hosts.return_value = list(hosts.keys())
    return nm


def _mock_port_result(host_ip: str, ports: dict) -> MagicMock:
    """ports format: {proto: {port_num: {'state': ..., 'name': ...}}}"""
    nm = MagicMock()
    nm.all_hosts.return_value = [host_ip]

    host_obj = MagicMock()
    host_obj.all_protocols.return_value = list(ports.keys())
    host_obj.__getitem__ = MagicMock(side_effect=lambda proto: ports[proto])
    nm.__getitem__ = MagicMock(return_value=host_obj)

    return nm


class TestNmapScannerDiscovery:
    @patch('scanner.nmap_wrapper.nmap.PortScanner')
    def test_finds_hosts(self, mock_cls):
        nm = _mock_discovery_result({
            '192.168.1.1': {},
            '192.168.1.5': {},
            '192.168.1.10': {},
        })
        mock_cls.return_value = nm

        scanner = NmapScanner()
        hosts = scanner.discover_hosts('192.168.1.0/24')

        assert len(hosts) == 3
        assert '192.168.1.1' in hosts
        nm.scan.assert_called_once()

    @patch('scanner.nmap_wrapper.nmap.PortScanner')
    def test_empty_network(self, mock_cls):
        nm = _mock_discovery_result({})
        mock_cls.return_value = nm

        scanner = NmapScanner()
        hosts = scanner.discover_hosts('10.0.0.0/24')
        assert hosts == []

    @patch('scanner.nmap_wrapper.nmap.PortScanner')
    def test_nmap_not_found(self, mock_cls):
        mock_cls.side_effect = nmap.PortScannerError('nmap not found')
        scanner = NmapScanner()
        with pytest.raises(NmapNotFound):
            scanner.discover_hosts('192.168.1.0/24')

    @patch('scanner.nmap_wrapper.nmap.PortScanner')
    def test_invalid_target(self, mock_cls):
        nm = MagicMock()
        nm.scan.side_effect = nmap.PortScannerError('Failed to resolve "garbage"')
        mock_cls.return_value = nm

        scanner = NmapScanner()
        with pytest.raises(InvalidTarget):
            scanner.discover_hosts('garbage')

    @patch('scanner.nmap_wrapper.nmap.PortScanner')
    def test_timeout(self, mock_cls):
        nm = MagicMock()
        nm.scan.side_effect = nmap.PortScannerError('Timeout reached')
        mock_cls.return_value = nm

        scanner = NmapScanner(timeout=5)
        with pytest.raises(ScanTimeout):
            scanner.discover_hosts('192.168.1.0/24')

    @patch('scanner.nmap_wrapper.nmap.PortScanner')
    def test_generic_error(self, mock_cls):
        nm = MagicMock()
        nm.scan.side_effect = nmap.PortScannerError('something weird')
        mock_cls.return_value = nm

        scanner = NmapScanner()
        with pytest.raises(ScanError):
            scanner.discover_hosts('192.168.1.0/24')


class TestNmapScannerPortScan:
    @patch('scanner.nmap_wrapper.nmap.PortScanner')
    def test_scan_ports(self, mock_cls):
        nm = _mock_port_result('10.0.0.1', {
            'tcp': {
                22: {'state': 'open', 'name': 'ssh'},
                80: {'state': 'open', 'name': 'http'},
                443: {'state': 'closed', 'name': 'https'},
            },
        })
        mock_cls.return_value = nm

        scanner = NmapScanner()
        results = scanner.scan_ports('10.0.0.1', '1-1000')

        assert len(results) == 3
        assert results[0] == PortResult(22, 'tcp', 'open', 'ssh')
        assert results[1] == PortResult(80, 'tcp', 'open', 'http')
        assert results[2] == PortResult(443, 'tcp', 'closed', 'https')

    @patch('scanner.nmap_wrapper.nmap.PortScanner')
    def test_no_service_hint(self, mock_cls):
        nm = _mock_port_result('10.0.0.1', {
            'tcp': {
                8080: {'state': 'open', 'name': ''},
            },
        })
        mock_cls.return_value = nm

        scanner = NmapScanner()
        results = scanner.scan_ports('10.0.0.1')
        assert results[0].service_hint is None

    @patch('scanner.nmap_wrapper.nmap.PortScanner')
    def test_host_down(self, mock_cls):
        nm = MagicMock()
        nm.all_hosts.return_value = []
        mock_cls.return_value = nm

        scanner = NmapScanner()
        results = scanner.scan_ports('10.0.0.99')
        assert results == []

    @patch('scanner.nmap_wrapper.nmap.PortScanner')
    def test_timeout(self, mock_cls):
        nm = MagicMock()
        nm.scan.side_effect = nmap.PortScannerError('Timeout error')
        mock_cls.return_value = nm

        scanner = NmapScanner()
        with pytest.raises(ScanTimeout):
            scanner.scan_ports('10.0.0.1')

    @patch('scanner.nmap_wrapper.nmap.PortScanner')
    def test_multi_protocol(self, mock_cls):
        nm = _mock_port_result('10.0.0.1', {
            'tcp': {80: {'state': 'open', 'name': 'http'}},
            'udp': {53: {'state': 'open', 'name': 'domain'}},
        })
        mock_cls.return_value = nm

        scanner = NmapScanner()
        results = scanner.scan_ports('10.0.0.1')
        protos = {r.protocol for r in results}
        assert 'tcp' in protos
        assert 'udp' in protos


class TestPortResultDataclass:
    def test_equality(self):
        a = PortResult(80, 'tcp', 'open', 'http')
        b = PortResult(80, 'tcp', 'open', 'http')
        assert a == b

    def test_default_service(self):
        p = PortResult(22, 'tcp', 'open')
        assert p.service_hint is None


class TestHostResultDataclass:
    def test_defaults(self):
        h = HostResult(ip='10.0.0.1')
        assert h.hostname is None
        assert h.ports == []

    def test_with_ports(self):
        h = HostResult(
            ip='10.0.0.1',
            hostname='web01',
            ports=[PortResult(80, 'tcp', 'open', 'http')],
        )
        assert len(h.ports) == 1


@pytest.mark.django_db
class TestTaskDiscover:
    @patch('scanner.nmap_wrapper.nmap.PortScanner')
    def test_creates_hosts(self, mock_cls, scan_target, scan):
        scan.status = Scan.Status.PENDING
        scan.save()

        nm = _mock_discovery_result({
            '192.168.1.5': {},
            '192.168.1.20': {},
        })
        mock_cls.return_value = nm

        from scanner.tasks import task_discover
        with patch('scanner.tasks.task_port_scan.delay') as mock_chain:
            result = task_discover(str(scan.id))

        assert result['hosts_found'] == 2
        assert Host.objects.filter(ip_address='192.168.1.5').exists()
        assert Host.objects.filter(ip_address='192.168.1.20').exists()
        assert ScanHost.objects.filter(scan=scan).count() == 2

        scan.refresh_from_db()
        assert scan.status == Scan.Status.RUNNING
        assert scan.host_count == 2

        mock_chain.assert_called_once_with(str(scan.id))

    @patch('scanner.nmap_wrapper.nmap.PortScanner')
    def test_handles_scan_error(self, mock_cls, scan_target, scan):
        scan.status = Scan.Status.PENDING
        scan.save()

        nm = MagicMock()
        nm.scan.side_effect = nmap.PortScannerError('Failed to resolve "bad"')
        mock_cls.return_value = nm

        from scanner.tasks import task_discover
        result = task_discover(str(scan.id))

        assert 'error' in result
        scan.refresh_from_db()
        assert scan.status == Scan.Status.FAILED
        assert scan.error_message

    @patch('scanner.nmap_wrapper.nmap.PortScanner')
    def test_reuses_existing_host(self, mock_cls, scan_target, scan, host):
        scan.status = Scan.Status.PENDING
        scan.save()

        nm = _mock_discovery_result({'192.168.1.10': {}})
        mock_cls.return_value = nm

        from scanner.tasks import task_discover
        with patch('scanner.tasks.task_port_scan.delay'):
            result = task_discover(str(scan.id))

        assert result['hosts_found'] == 1
        assert Host.objects.filter(ip_address='192.168.1.10').count() == 1


@pytest.mark.django_db
class TestTaskPortScan:
    @patch('scanner.nmap_wrapper.nmap.PortScanner')
    def test_creates_ports(self, mock_cls, scan_target, scan, host, scan_host):
        scan.phase = Scan.Phase.DISCOVERY
        scan.status = Scan.Status.RUNNING
        scan.save()

        nm = _mock_port_result(str(host.ip_address), {
            'tcp': {
                22: {'state': 'open', 'name': 'ssh'},
                80: {'state': 'open', 'name': 'http'},
            },
        })
        mock_cls.return_value = nm

        from scanner.tasks import task_port_scan
        with patch('scanner.tasks.task_fingerprint.delay') as mock_chain:
            result = task_port_scan(str(scan.id))

        assert result['ports_found'] == 2
        assert Port.objects.filter(scan_host=scan_host).count() == 2
        assert Port.objects.filter(port_number=22, nmap_service='ssh').exists()

        scan.refresh_from_db()
        assert scan.port_count == 2
        mock_chain.assert_called_once_with(str(scan.id))

    @patch('scanner.nmap_wrapper.nmap.PortScanner')
    def test_no_hosts(self, mock_cls, scan_target, scan):
        scan.status = Scan.Status.RUNNING
        scan.save()

        from scanner.tasks import task_port_scan
        result = task_port_scan(str(scan.id))

        assert result['ports_found'] == 0
        scan.refresh_from_db()
        assert scan.status == Scan.Status.COMPLETED

    @patch('scanner.nmap_wrapper.nmap.PortScanner')
    def test_host_unreachable(self, mock_cls, scan_target, scan, host, scan_host):
        scan.status = Scan.Status.RUNNING
        scan.save()

        nm = MagicMock()
        nm.scan.side_effect = nmap.PortScannerError('Timeout error')
        mock_cls.return_value = nm

        from scanner.tasks import task_port_scan
        with patch('scanner.tasks.task_fingerprint.delay'):
            result = task_port_scan(str(scan.id))

        assert result['ports_found'] == 0
        scan_host.refresh_from_db()
        assert scan_host.is_up is False

    @patch('scanner.nmap_wrapper.nmap.PortScanner')
    def test_updates_existing_port(self, mock_cls, scan_target, scan, host, scan_host, port):
        scan.status = Scan.Status.RUNNING
        scan.save()

        nm = _mock_port_result(str(host.ip_address), {
            'tcp': {
                80: {'state': 'filtered', 'name': 'http'},
            },
        })
        mock_cls.return_value = nm

        from scanner.tasks import task_port_scan
        result = task_port_scan(str(scan.id))

        assert result['ports_found'] == 1
        port.refresh_from_db()
        assert port.state == 'filtered'
