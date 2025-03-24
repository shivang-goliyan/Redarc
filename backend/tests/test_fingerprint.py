import asyncio
import json
from pathlib import Path
from unittest.mock import AsyncMock, patch, MagicMock

import pytest

from scanner.fingerprint import FingerprintEngine, FingerprintResult, PROBE_TIMEOUT
from scanner.models import Scan, ScanHost, Port, ServiceFingerprint


SIGS_PATH = Path(__file__).resolve().parent.parent / 'scanner' / 'signatures' / 'signatures.json'


def _engine():
    return FingerprintEngine(SIGS_PATH)


class TestSignatureLoading:
    def test_loads_signatures(self):
        engine = _engine()
        assert len(engine._signatures) > 0

    def test_all_have_required_fields(self):
        engine = _engine()
        for sig in engine._signatures:
            assert 'service' in sig
            assert 'protocol' in sig
            assert 'probes' in sig
            for probe in sig['probes']:
                assert 'type' in probe
                assert 'match' in probe
                assert 'confidence' in probe

    def test_bad_path_raises(self):
        with pytest.raises(FileNotFoundError):
            FingerprintEngine('/tmp/nonexistent_sigs.json')


class TestHTTPFingerprint:
    def test_nginx_header(self):
        engine = _engine()
        probe_data = {
            'headers': {'server': 'nginx/1.24.0', 'content-type': 'text/html'},
            'body': '<html><body>hi</body></html>',
            'status': '200',
        }
        result = engine._match_signatures('http', probe_data)
        assert result is not None
        assert result.service_name == 'nginx'
        assert result.service_version == '1.24.0'
        assert result.confidence == pytest.approx(0.95, abs=0.01)
        assert 'cpe:2.3:a:nginx:nginx:1.24.0' in result.cpe_string

    def test_nginx_bare_header(self):
        engine = _engine()
        probe_data = {
            'headers': {'server': 'nginx'},
            'body': '',
            'status': '200',
        }
        result = engine._match_signatures('http', probe_data)
        assert result is not None
        assert result.service_name == 'nginx'
        # no version extracted → lower confidence
        assert result.service_version is None
        assert result.confidence < 0.95

    def test_nginx_body_fallback(self):
        engine = _engine()
        probe_data = {
            'headers': {'content-type': 'text/html'},
            'body': '<html><head><title>404</title></head><body><center>nginx/1.22.1</center></body></html>',
            'status': '404',
        }
        result = engine._match_signatures('http', probe_data)
        assert result is not None
        assert result.service_name == 'nginx'
        assert result.service_version == '1.22.1'

    def test_apache_header(self):
        engine = _engine()
        probe_data = {
            'headers': {'server': 'Apache/2.4.58 (Ubuntu)'},
            'body': '',
            'status': '200',
        }
        result = engine._match_signatures('http', probe_data)
        assert result is not None
        assert result.service_name == 'apache'
        assert result.service_version == '2.4.58'
        assert 'http_server' in result.cpe_string

    def test_iis_detection(self):
        engine = _engine()
        probe_data = {
            'headers': {'server': 'Microsoft-IIS/10.0', 'x-powered-by': 'ASP.NET'},
            'body': '',
            'status': '200',
        }
        result = engine._match_signatures('http', probe_data)
        assert result is not None
        assert result.service_name == 'iis'
        assert result.service_version == '10.0'

    def test_tomcat_body(self):
        engine = _engine()
        probe_data = {
            'headers': {'server': 'Apache-Coyote/1.1'},
            'body': '<h1>Apache Tomcat/9.0.85</h1>',
            'status': '200',
        }
        result = engine._match_signatures('http', probe_data)
        assert result is not None
        assert result.service_name == 'tomcat'

    def test_no_match(self):
        engine = _engine()
        probe_data = {
            'headers': {'server': 'LiteSpeed'},
            'body': 'custom page',
            'status': '200',
        }
        result = engine._match_signatures('http', probe_data)
        assert result is None




class TestSSHFingerprint:
    def test_openssh_banner(self):
        engine = _engine()
        banner = b'SSH-2.0-OpenSSH_9.6p1 Ubuntu-3ubuntu13\r\n'
        result = engine._match_signatures('ssh', banner)
        assert result is not None
        assert result.service_name == 'openssh'
        assert result.service_version == '9.6p1'
        assert result.confidence == pytest.approx(0.95, abs=0.01)

    def test_openssh_minimal(self):
        engine = _engine()
        banner = b'SSH-2.0-OpenSSH_8.9\r\n'
        result = engine._match_signatures('ssh', banner)
        assert result is not None
        assert result.service_version == '8.9'

    def test_dropbear_no_match(self):
        engine = _engine()
        banner = b'SSH-2.0-dropbear_2022.83\r\n'
        result = engine._match_signatures('ssh', banner)
        # should still get a low-confidence SSH match from protocol-only probe
        if result is not None:
            assert result.confidence < 0.6


class TestMySQLFingerprint:
    def test_mysql_greeting(self):
        engine = _engine()
        # simulated greeting containing version string
        greeting = b'\x4a\x00\x00\x00\x0a8.0.36\x00' + b'\x00' * 40 + b'mysql_native_password\x00'
        result = engine._match_signatures('mysql', greeting)
        assert result is not None
        assert result.service_name == 'mysql'

    def test_mariadb_variant(self):
        engine = _engine()
        greeting = b'\x4a\x00\x00\x00\x0a11.3.2-MariaDB\x00' + b'\x00' * 20
        result = engine._match_signatures('mysql', greeting)
        assert result is not None
        assert result.service_version == '11.3.2'


class TestRedisFingerprint:
    def test_redis_info(self):
        engine = _engine()
        info_resp = b'$1234\r\nredis_version:7.2.4\r\nredis_mode:standalone\r\n'
        result = engine._match_signatures('redis', info_resp)
        assert result is not None
        assert result.service_name == 'redis'
        assert result.service_version == '7.2.4'
        assert result.confidence == pytest.approx(0.95, abs=0.01)

    def test_redis_noauth(self):
        engine = _engine()
        resp = b'-NOAUTH Authentication required.\r\n'
        result = engine._match_signatures('redis', resp)
        assert result is not None
        assert result.service_name == 'redis'
        assert result.confidence < 0.80


class TestSMTPFingerprint:
    def test_postfix_banner(self):
        engine = _engine()
        banner = b'220 mail.example.com ESMTP Postfix (Ubuntu)\r\n250-PIPELINING\r\n'
        result = engine._match_signatures('smtp', banner)
        assert result is not None
        assert result.service_name == 'postfix'

    def test_exim_banner(self):
        engine = _engine()
        banner = b'220 mail.example.com ESMTP Exim 4.97.1 Tue, 01 Jan 2025\r\n'
        result = engine._match_signatures('smtp', banner)
        assert result is not None
        assert result.service_name == 'exim'
        assert result.service_version == '4.97.1'




class TestCPEGeneration:
    def test_full_cpe(self):
        engine = _engine()
        sig = {'service': 'nginx', 'vendor': 'nginx', 'product': 'nginx'}
        cpe = engine._build_cpe(sig, '1.24.0')
        assert cpe == 'cpe:2.3:a:nginx:nginx:1.24.0:*:*:*:*:*:*:*'

    def test_cpe_no_version(self):
        engine = _engine()
        sig = {'service': 'nginx', 'vendor': 'nginx', 'product': 'nginx'}
        cpe = engine._build_cpe(sig, None)
        assert cpe == 'cpe:2.3:a:nginx:nginx:*:*:*:*:*:*:*:*'

    def test_cpe_vendor_override(self):
        engine = _engine()
        sig = {'service': 'openssh', 'vendor': 'openbsd', 'product': 'openssh'}
        cpe = engine._build_cpe(sig, '9.6p1')
        assert 'openbsd:openssh:9.6p1' in cpe


class TestConfidenceScoring:
    def test_version_match_full_confidence(self):
        engine = _engine()
        probe_data = {'headers': {'server': 'nginx/1.24.0'}, 'body': '', 'status': '200'}
        result = engine._match_signatures('http', probe_data)
        # base 0.95 * quality 1.0 = 0.95
        assert result.confidence == pytest.approx(0.95, abs=0.01)

    def test_no_version_reduced(self):
        engine = _engine()
        probe_data = {'headers': {'server': 'nginx'}, 'body': '', 'status': '200'}
        result = engine._match_signatures('http', probe_data)
        # base 0.95 * quality 0.7 = 0.665
        assert result.confidence == pytest.approx(0.665, abs=0.01)

    def test_best_match_wins(self):
        """When multiple probes match, highest confidence wins."""
        engine = _engine()
        probe_data = {
            'headers': {'server': 'nginx/1.24.0'},
            'body': '<center>nginx/1.24.0</center>',
            'status': '200',
        }
        result = engine._match_signatures('http', probe_data)
        # header probe (0.95) should beat body probe (0.85)
        assert result.probe_type == 'http_header'
        assert result.confidence >= 0.90


class TestProtocolGuessing:
    def test_http_port(self):
        engine = _engine()
        assert engine._guess_protocol(80) == 'http'
        assert engine._guess_protocol(443) == 'http'
        assert engine._guess_protocol(8080) == 'http'

    def test_ssh_port(self):
        engine = _engine()
        assert engine._guess_protocol(22) == 'ssh'

    def test_nmap_hint_overrides(self):
        engine = _engine()
        assert engine._guess_protocol(9999, nmap_hint='http') == 'http'
        assert engine._guess_protocol(2222, nmap_hint='ssh') == 'ssh'

    def test_unknown_port(self):
        engine = _engine()
        assert engine._guess_protocol(31337) == 'unknown'




class TestProbeTimeout:
    def test_connection_refused(self):
        engine = _engine()
        result = asyncio.run(engine.fingerprint_port('127.0.0.1', 1))
        # should return None, not raise
        assert result is None

    def test_unknown_protocol_returns_none(self):
        engine = _engine()
        result = asyncio.run(engine.fingerprint_port('127.0.0.1', 31337))
        assert result is None


class TestFingerprintPort:
    @patch.object(FingerprintEngine, '_run_probe', new_callable=AsyncMock)
    def test_returns_match(self, mock_probe):
        mock_probe.return_value = {
            'headers': {'server': 'nginx/1.24.0'},
            'body': '',
            'status': '200',
        }
        engine = _engine()
        result = asyncio.run(engine.fingerprint_port('10.0.0.1', 80))
        assert result is not None
        assert result.service_name == 'nginx'

    @patch.object(FingerprintEngine, '_run_probe', new_callable=AsyncMock)
    def test_no_probe_data(self, mock_probe):
        mock_probe.return_value = None
        engine = _engine()
        result = asyncio.run(engine.fingerprint_port('10.0.0.1', 80))
        assert result is None


class TestFingerprintHost:
    @patch.object(FingerprintEngine, '_run_probe', new_callable=AsyncMock)
    def test_concurrent_probes(self, mock_probe):
        async def side_effect(host, port, protocol):
            if port == 80:
                return {'headers': {'server': 'nginx/1.24.0'}, 'body': '', 'status': '200'}
            if port == 22:
                return b'SSH-2.0-OpenSSH_9.6p1\r\n'
            return None

        mock_probe.side_effect = side_effect
        engine = _engine()

        ports = [
            {'port': 80, 'protocol': 'tcp', 'nmap_service': 'http'},
            {'port': 22, 'protocol': 'tcp', 'nmap_service': 'ssh'},
            {'port': 31337, 'protocol': 'tcp', 'nmap_service': None},
        ]
        results = asyncio.run(engine.fingerprint_host('10.0.0.1', ports))

        assert len(results) == 2
        # sorted by confidence descending
        assert results[0].confidence >= results[1].confidence

    @patch.object(FingerprintEngine, '_run_probe', new_callable=AsyncMock)
    def test_handles_exceptions(self, mock_probe):
        mock_probe.side_effect = ConnectionRefusedError("nope")
        engine = _engine()
        ports = [{'port': 80, 'protocol': 'tcp', 'nmap_service': 'http'}]
        results = asyncio.run(engine.fingerprint_host('10.0.0.1', ports))
        assert results == []


@pytest.mark.django_db
class TestTaskFingerprint:
    @patch('scanner.tasks.task_cve_lookup')
    @patch.object(FingerprintEngine, 'fingerprint_port', new_callable=AsyncMock)
    def test_creates_fingerprints(self, mock_fp, mock_cve_task, scan_target, scan, host, scan_host, port):
        scan.status = Scan.Status.RUNNING
        scan.phase = Scan.Phase.PORT_SCAN
        scan.save()

        mock_fp.return_value = FingerprintResult(
            service_name='nginx',
            service_version='1.24.0',
            confidence=0.95,
            probe_type='http_header',
            raw_response='HTTP 200\nserver: nginx/1.24.0',
            cpe_string='cpe:2.3:a:nginx:nginx:1.24.0:*:*:*:*:*:*:*',
        )

        from scanner.tasks import task_fingerprint
        result = task_fingerprint(str(scan.id))

        assert result['fingerprints'] == 1
        fp = ServiceFingerprint.objects.get(port=port)
        assert fp.service_name == 'nginx'
        assert fp.service_version == '1.24.0'
        assert fp.confidence == pytest.approx(0.95)

        scan.refresh_from_db()
        assert scan.phase == Scan.Phase.FINGERPRINT
        mock_cve_task.delay.assert_called_once_with(str(scan.id))

    def test_no_open_ports(self, scan_target, scan, host, scan_host):
        """Closed ports get skipped."""
        scan.status = Scan.Status.RUNNING
        scan.save()

        Port.objects.create(scan_host=scan_host, port_number=80, protocol='tcp', state='filtered')

        from scanner.tasks import task_fingerprint
        result = task_fingerprint(str(scan.id))

        assert result['fingerprints'] == 0
        assert ServiceFingerprint.objects.count() == 0

    @patch.object(FingerprintEngine, 'fingerprint_port', new_callable=AsyncMock)
    def test_probe_failure_continues(self, mock_fp, scan_target, scan, host, scan_host):
        scan.status = Scan.Status.RUNNING
        scan.save()

        Port.objects.create(scan_host=scan_host, port_number=80, protocol='tcp', state='open')
        Port.objects.create(scan_host=scan_host, port_number=22, protocol='tcp', state='open')

        async def flaky_fp(host, port_num, **kwargs):
            if port_num == 80:
                raise ConnectionRefusedError("down")
            return FingerprintResult(
                service_name='openssh',
                service_version='9.6p1',
                confidence=0.95,
                probe_type='banner',
                raw_response='SSH-2.0-OpenSSH_9.6p1',
                cpe_string='cpe:2.3:a:openbsd:openssh:9.6p1:*:*:*:*:*:*:*',
            )
        mock_fp.side_effect = flaky_fp

        from scanner.tasks import task_fingerprint
        result = task_fingerprint(str(scan.id))

        assert result['fingerprints'] == 1
        assert ServiceFingerprint.objects.count() == 1

