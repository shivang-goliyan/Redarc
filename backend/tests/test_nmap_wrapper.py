from unittest.mock import patch, MagicMock

import pytest
import nmap

from scanner.nmap_wrapper import (
    NmapScanner, PortResult, HostResult,
    NmapNotFound, ScanTimeout, InvalidTarget, ScanError,
)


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
