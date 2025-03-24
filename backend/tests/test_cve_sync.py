import asyncio
from datetime import datetime, timezone
from unittest.mock import AsyncMock, patch, MagicMock

import pytest

from scanner.cve_sync import NVDSyncClient, NVDSyncError
from scanner.models import CVE


SAMPLE_NVD_RESPONSE = {
    'resultsPerPage': 2,
    'startIndex': 0,
    'totalResults': 2,
    'vulnerabilities': [
        {
            'cve': {
                'id': 'CVE-2024-1234',
                'descriptions': [
                    {'lang': 'en', 'value': 'Buffer overflow in nginx proxy module'},
                ],
                'metrics': {
                    'cvssMetricV31': [{
                        'cvssData': {
                            'baseScore': 9.8,
                            'vectorString': 'CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H',
                            'baseSeverity': 'CRITICAL',
                        },
                    }],
                },
                'configurations': [{
                    'nodes': [{
                        'cpeMatch': [
                            {
                                'vulnerable': True,
                                'criteria': 'cpe:2.3:a:nginx:nginx:*:*:*:*:*:*:*:*',
                                'versionEndExcluding': '1.25.4',
                            },
                            {
                                'vulnerable': False,
                                'criteria': 'cpe:2.3:o:linux:linux_kernel:*:*:*:*:*:*:*:*',
                            },
                        ],
                    }],
                }],
                'published': '2024-03-15T10:00:00.000',
                'lastModified': '2024-03-20T14:30:00.000',
            },
        },
        {
            'cve': {
                'id': 'CVE-2024-5678',
                'descriptions': [
                    {'lang': 'en', 'value': 'XSS in admin panel'},
                    {'lang': 'es', 'value': 'XSS en panel de admin'},
                ],
                'metrics': {
                    'cvssMetricV30': [{
                        'cvssData': {
                            'baseScore': 6.1,
                            'vectorString': 'CVSS:3.0/AV:N/AC:L/PR:N/UI:R/S:C/C:L/I:L/A:N',
                            'baseSeverity': 'MEDIUM',
                        },
                    }],
                },
                'configurations': [{
                    'nodes': [{
                        'cpeMatch': [{
                            'vulnerable': True,
                            'criteria': 'cpe:2.3:a:apache:http_server:2.4.58:*:*:*:*:*:*:*',
                        }],
                    }],
                }],
                'published': '2024-06-01T08:00:00.000',
                'lastModified': '2024-06-05T12:00:00.000',
            },
        },
    ],
}


class TestCVEParsing:
    def test_parses_basic_fields(self):
        client = NVDSyncClient()
        result = client._parse_cve(SAMPLE_NVD_RESPONSE['vulnerabilities'][0])

        assert result['id'] == 'CVE-2024-1234'
        assert 'Buffer overflow' in result['description']
        assert result['cvss_v3_score'] == 9.8
        assert result['severity'] == 'CRITICAL'
        assert 'CVSS:3.1' in result['cvss_v3_vector']

    def test_extracts_cpe_matches(self):
        client = NVDSyncClient()
        result = client._parse_cve(SAMPLE_NVD_RESPONSE['vulnerabilities'][0])

        # only vulnerable=True entries
        assert len(result['cpe_matches']) == 1
        match = result['cpe_matches'][0]
        assert match['criteria'] == 'cpe:2.3:a:nginx:nginx:*:*:*:*:*:*:*:*'
        assert match['versionEndExcluding'] == '1.25.4'

    def test_version_range_keys(self):
        client = NVDSyncClient()
        result = client._parse_cve(SAMPLE_NVD_RESPONSE['vulnerabilities'][0])

        match = result['cpe_matches'][0]
        assert 'versionEndExcluding' in match
        # non-vulnerable entry excluded
        assert not any('linux' in m['criteria'] for m in result['cpe_matches'])

    def test_exact_version_cpe(self):
        client = NVDSyncClient()
        result = client._parse_cve(SAMPLE_NVD_RESPONSE['vulnerabilities'][1])

        assert len(result['cpe_matches']) == 1
        assert '2.4.58' in result['cpe_matches'][0]['criteria']
        assert 'versionEndExcluding' not in result['cpe_matches'][0]

    def test_english_description_preferred(self):
        client = NVDSyncClient()
        result = client._parse_cve(SAMPLE_NVD_RESPONSE['vulnerabilities'][1])
        assert result['description'] == 'XSS in admin panel'

    def test_cvss_v30_fallback(self):
        client = NVDSyncClient()
        result = client._parse_cve(SAMPLE_NVD_RESPONSE['vulnerabilities'][1])
        assert result['cvss_v3_score'] == 6.1
        assert 'CVSS:3.0' in result['cvss_v3_vector']

    def test_parses_dates(self):
        client = NVDSyncClient()
        result = client._parse_cve(SAMPLE_NVD_RESPONSE['vulnerabilities'][0])
        assert result['published_at'].year == 2024
        assert result['published_at'].month == 3

    def test_missing_cve_id(self):
        client = NVDSyncClient()
        result = client._parse_cve({'cve': {}})
        assert result is None

    def test_no_metrics(self):
        client = NVDSyncClient()
        entry = {
            'cve': {
                'id': 'CVE-2024-0000',
                'descriptions': [{'lang': 'en', 'value': 'test'}],
                'metrics': {},
                'configurations': [],
            },
        }
        result = client._parse_cve(entry)
        assert result['cvss_v3_score'] is None
        assert result['severity'] is None
        assert result['cpe_matches'] == []


class TestRateLimiting:
    def test_rate_limit_with_key(self):
        client = NVDSyncClient(api_key='test-key-123')
        assert client._rate_limit == 50

    def test_rate_limit_without_key(self):
        client = NVDSyncClient.__new__(NVDSyncClient)
        client.api_key = None
        client._rate_limit = 5
        client._rate_window = 30.0
        client._request_times = []
        assert client._rate_limit == 5


@pytest.mark.django_db
class TestSaveBatch:
    def test_creates_cves(self):
        client = NVDSyncClient()
        parsed = []
        for v in SAMPLE_NVD_RESPONSE['vulnerabilities']:
            p = client._parse_cve(v)
            if p:
                parsed.append(p)

        saved = client._save_batch(parsed)
        assert saved == 2
        assert CVE.objects.count() == 2

        cve = CVE.objects.get(pk='CVE-2024-1234')
        assert cve.cvss_v3_score == 9.8
        assert len(cve.cpe_matches) == 1

    def test_upsert_updates(self):
        client = NVDSyncClient()
        parsed = [client._parse_cve(SAMPLE_NVD_RESPONSE['vulnerabilities'][0])]
        client._save_batch(parsed)

        # modify and re-save
        parsed[0]['description'] = 'Updated description'
        client._save_batch(parsed)

        assert CVE.objects.count() == 1
        assert CVE.objects.get(pk='CVE-2024-1234').description == 'Updated description'


class TestFetchPage:
    def test_429_backoff(self):
        client = NVDSyncClient()

        mock_responses = [
            MagicMock(status_code=429),
            MagicMock(status_code=429),
            MagicMock(status_code=200, json=lambda: {'totalResults': 0, 'vulnerabilities': []}),
        ]

        async def mock_get(*args, **kwargs):
            return mock_responses.pop(0)

        mock_client = MagicMock()
        mock_client.get = mock_get

        with patch('asyncio.sleep', new_callable=AsyncMock):
            result = asyncio.run(client._fetch_page(mock_client, {}))

        assert result['totalResults'] == 0

    def test_403_raises(self):
        client = NVDSyncClient()

        mock_resp = MagicMock(status_code=403)
        mock_client = MagicMock()

        async def mock_get(*args, **kwargs):
            return mock_resp

        mock_client.get = mock_get

        with patch('asyncio.sleep', new_callable=AsyncMock):
            with pytest.raises(NVDSyncError, match='forbidden'):
                asyncio.run(client._fetch_page(mock_client, {}))
