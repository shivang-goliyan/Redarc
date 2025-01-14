import logging
from celery import shared_task

logger = logging.getLogger(__name__)


@shared_task
def sync_nvd_cves() -> dict[str, int]:
    """Pull latest CVE data from NVD. Implemented in Phase 3."""
    logger.info("NVD sync not yet implemented")
    return {'synced': 0}


@shared_task
def cleanup_stale_scans() -> int:
    """Mark scans stuck in 'running' for >1hr as failed."""
    from django.utils import timezone
    from datetime import timedelta
    from .models import Scan

    cutoff = timezone.now() - timedelta(hours=1)
    stale = Scan.objects.filter(
        status=Scan.Status.RUNNING,
        started_at__lt=cutoff,
    )
    count = stale.update(
        status=Scan.Status.FAILED,
        error_message='Scan timed out after 1 hour',
    )
    if count:
        logger.warning("Marked %d stale scans as failed", count)
    return count
