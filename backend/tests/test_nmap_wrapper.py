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
