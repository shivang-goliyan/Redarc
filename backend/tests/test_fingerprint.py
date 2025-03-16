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


