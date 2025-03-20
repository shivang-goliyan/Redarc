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
