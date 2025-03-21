import asyncio
import logging
import time
from datetime import datetime, timezone as tz

import httpx
from django.conf import settings
from django.utils.dateparse import parse_datetime

from .models import CVE

logger = logging.getLogger(__name__)

NVD_API_BASE = 'https://services.nvd.nist.gov/rest/json/cves/2.0'
PAGE_SIZE = 2000


class NVDSyncError(Exception):
    pass


class NVDSyncClient:
    def __init__(self, api_key: str | None = None) -> None:
        self.api_key = api_key or getattr(settings, 'NVD_API_KEY', '') or None
        self._rate_limit = 50 if self.api_key else 5
        self._rate_window = 30.0
        self._request_times: list[float] = []

    async def _throttle(self) -> None:
        now = time.monotonic()
        self._request_times = [
            t for t in self._request_times
            if now - t < self._rate_window
        ]
        if len(self._request_times) >= self._rate_limit:
            sleep_for = self._rate_window - (now - self._request_times[0])
            if sleep_for > 0:
                logger.debug("Rate limit reached, waiting %.1fs", sleep_for)
                await asyncio.sleep(sleep_for)
        self._request_times.append(time.monotonic())

    async def _fetch_page(
        self, client: httpx.AsyncClient, params: dict, max_retries: int = 5
    ) -> dict:
        for attempt in range(max_retries):
            await self._throttle()

            resp = await client.get(NVD_API_BASE, params=params)

            if resp.status_code == 200:
                return resp.json()

            if resp.status_code == 429:
                backoff = min(2 ** attempt * 6, 120)
                logger.warning("NVD returned 429, retrying in %ds (attempt %d)", backoff, attempt + 1)
                await asyncio.sleep(backoff)
                continue

            if resp.status_code == 403:
                raise NVDSyncError("NVD API key invalid or forbidden")

            resp.raise_for_status()

        raise NVDSyncError(f"NVD API request failed after {max_retries} retries")

    def _parse_cve(self, nvd_entry: dict) -> dict | None:
        """Pull out the fields we actually store from an NVD vulnerability object."""
        cve = nvd_entry.get('cve', {})
        cve_id = cve.get('id')
        if not cve_id:
            return None

        # english description
        descriptions = cve.get('descriptions', [])
        desc = ''
        for d in descriptions:
            if d.get('lang') == 'en':
                desc = d.get('value', '')
                break

        # CVSS v3.1 first, fall back to v3.0
        cvss_score = None
        cvss_vector = None
        severity = None
        metrics = cve.get('metrics', {})
        for metric_key in ('cvssMetricV31', 'cvssMetricV30'):
            entries = metrics.get(metric_key, [])
            if entries:
                cvss_data = entries[0].get('cvssData', {})
                cvss_score = cvss_data.get('baseScore')
                cvss_vector = cvss_data.get('vectorString')
                severity = cvss_data.get('baseSeverity')
                break

        # CPE match criteria from configurations
        cpe_matches = []
        for config in cve.get('configurations', []):
            for node in config.get('nodes', []):
                self._extract_cpe_matches(node, cpe_matches)

        published = cve.get('published')
        last_modified = cve.get('lastModified')

        return {
            'id': cve_id,
            'description': desc[:4096],
            'cvss_v3_score': cvss_score,
            'cvss_v3_vector': cvss_vector,
            'severity': severity,
            'cpe_matches': cpe_matches,
            'published_at': self._parse_nvd_date(published),
            'last_modified': self._parse_nvd_date(last_modified),
        }

    def _extract_cpe_matches(self, node: dict, out: list[dict]) -> None:
        for match in node.get('cpeMatch', []):
            if not match.get('vulnerable', False):
                continue
            entry: dict = {'criteria': match['criteria']}
            for key in ('versionStartIncluding', 'versionStartExcluding',
                        'versionEndIncluding', 'versionEndExcluding'):
                if key in match:
                    entry[key] = match[key]
            out.append(entry)

    @staticmethod
    def _parse_nvd_date(raw: str | None) -> datetime | None:
        if not raw:
            return None
        dt = parse_datetime(raw)
        if dt and dt.tzinfo is None:
            dt = dt.replace(tzinfo=tz.utc)
        return dt

    def _save_batch(self, parsed: list[dict]) -> int:
        """Upsert a batch of parsed CVE dicts."""
        from django.utils import timezone as djtz

        now = djtz.now()
        objs = []
        for data in parsed:
            objs.append(CVE(
                id=data['id'],
                description=data['description'],
                cvss_v3_score=data['cvss_v3_score'],
                cvss_v3_vector=data['cvss_v3_vector'],
                severity=data['severity'],
                cpe_matches=data['cpe_matches'],
                published_at=data['published_at'],
                last_modified=data['last_modified'],
                synced_at=now,
            ))

        if not objs:
            return 0

        CVE.objects.bulk_create(
            objs,
            update_conflicts=True,
            unique_fields=['id'],
            update_fields=[
                'description', 'cvss_v3_score', 'cvss_v3_vector',
                'severity', 'cpe_matches', 'published_at',
                'last_modified', 'synced_at',
            ],
        )
        return len(objs)

    async def sync_full(self) -> int:
        """Paginated full sync of all CVEs from NVD API 2.0."""
        headers: dict[str, str] = {}
        if self.api_key:
            headers['apiKey'] = self.api_key

        total_synced = 0
        start_index = 0

        async with httpx.AsyncClient(headers=headers, timeout=60.0) as client:
            while True:
                params = {
                    'startIndex': start_index,
                    'resultsPerPage': PAGE_SIZE,
                }
                data = await self._fetch_page(client, params)
                total_results = data.get('totalResults', 0)
                vulns = data.get('vulnerabilities', [])

                if not vulns:
                    break

                parsed = [p for v in vulns if (p := self._parse_cve(v))]
                saved = self._save_batch(parsed)
                total_synced += saved
                start_index += len(vulns)

                if total_synced % 10_000 < PAGE_SIZE:
                    logger.info("NVD full sync: %d / %d CVEs", total_synced, total_results)

                if start_index >= total_results:
                    break

        logger.info("NVD full sync done — %d CVEs total", total_synced)
        return total_synced

    async def sync_incremental(self, since: datetime) -> int:
        """Sync CVEs modified since `since`."""
        headers: dict[str, str] = {}
        if self.api_key:
            headers['apiKey'] = self.api_key

        since_str = since.strftime('%Y-%m-%dT%H:%M:%S.000')
        now_str = datetime.now(tz.utc).strftime('%Y-%m-%dT%H:%M:%S.000')

        total_synced = 0
        start_index = 0

        async with httpx.AsyncClient(headers=headers, timeout=60.0) as client:
            while True:
                params = {
                    'startIndex': start_index,
                    'resultsPerPage': PAGE_SIZE,
                    'lastModStartDate': since_str,
                    'lastModEndDate': now_str,
                }
                data = await self._fetch_page(client, params)
                total_results = data.get('totalResults', 0)
                vulns = data.get('vulnerabilities', [])

                if not vulns:
                    break

                parsed = [p for v in vulns if (p := self._parse_cve(v))]
                saved = self._save_batch(parsed)
                total_synced += saved
                start_index += len(vulns)

                if start_index >= total_results:
                    break

        logger.info("NVD incremental sync: %d CVEs since %s", total_synced, since_str)
        return total_synced
