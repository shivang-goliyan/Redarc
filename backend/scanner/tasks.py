import logging
from celery import shared_task
from django.core.cache import cache

logger = logging.getLogger(__name__)

PROGRESS_KEY = 'scan:{scan_id}:progress'


def _set_progress(scan_id: str, phase: str, pct: int) -> None:
    cache.set(PROGRESS_KEY.format(scan_id=scan_id), {'phase': phase, 'pct': pct}, timeout=3600)


@shared_task(bind=True, max_retries=0)
def task_discover(self, scan_id: str) -> dict:
    """Run host discovery for a scan, then kick off port scanning."""
    from django.utils import timezone
    from .models import Scan, Host, ScanHost
    from .nmap_wrapper import NmapScanner, ScanError

    scan = Scan.objects.select_related('target').get(pk=scan_id)
    scan.status = Scan.Status.RUNNING
    scan.phase = Scan.Phase.DISCOVERY
    scan.started_at = timezone.now()
    scan.celery_task_id = self.request.id
    scan.save(update_fields=['status', 'phase', 'started_at', 'celery_task_id'])

    _set_progress(scan_id, 'discovery', 0)

    try:
        scanner = NmapScanner(timeout=scan.target.port_range and 300 or 300)
        ips = scanner.discover_hosts(scan.target.target)
    except ScanError as exc:
        scan.status = Scan.Status.FAILED
        scan.error_message = str(exc)
        scan.completed_at = timezone.now()
        scan.save(update_fields=['status', 'error_message', 'completed_at'])
        logger.error("Discovery failed for scan %s: %s", scan_id, exc)
        return {'error': str(exc)}

    host_count = 0
    for ip in ips:
        host, _ = Host.objects.get_or_create(ip_address=ip)
        ScanHost.objects.get_or_create(scan=scan, host=host, defaults={'is_up': True})
        host_count += 1

    scan.host_count = host_count
    scan.save(update_fields=['host_count'])
    _set_progress(scan_id, 'discovery', 100)

    logger.info("Scan %s discovery done — %d hosts", scan_id, host_count)

    # chain into port scanning
    task_port_scan.delay(scan_id)
    return {'hosts_found': host_count}


@shared_task(bind=True, max_retries=0)
def task_port_scan(self, scan_id: str) -> dict:
    """Scan ports on every host linked to this scan."""
    from django.utils import timezone
    from .models import Scan, ScanHost, Port
    from .nmap_wrapper import NmapScanner, ScanError

    scan = Scan.objects.select_related('target').get(pk=scan_id)
    scan.phase = Scan.Phase.PORT_SCAN
    scan.save(update_fields=['phase'])

    _set_progress(scan_id, 'port_scan', 0)

    scan_hosts = list(ScanHost.objects.filter(scan=scan).select_related('host'))
    total = len(scan_hosts)

    if not total:
        scan.status = Scan.Status.COMPLETED
        scan.completed_at = timezone.now()
        scan.save(update_fields=['status', 'completed_at'])
        return {'ports_found': 0}

    scanner = NmapScanner()
    port_range = scan.target.port_range or '1-1000'
    total_ports = 0

    for idx, sh in enumerate(scan_hosts):
        ip = str(sh.host.ip_address)
        try:
            results = scanner.scan_ports(ip, port_range)
        except ScanError as exc:
            logger.warning("Port scan failed for %s in scan %s: %s", ip, scan_id, exc)
            sh.is_up = False
            sh.save(update_fields=['is_up'])
            continue

        for pr in results:
            Port.objects.update_or_create(
                scan_host=sh,
                port_number=pr.port,
                protocol=pr.protocol,
                defaults={
                    'state': pr.state,
                    'nmap_service': pr.service_hint,
                },
            )
            total_ports += 1

        pct = int(((idx + 1) / total) * 100)
        _set_progress(scan_id, 'port_scan', pct)

    scan.port_count = total_ports
    scan.status = Scan.Status.COMPLETED
    scan.completed_at = timezone.now()
    scan.save(update_fields=['port_count', 'status', 'completed_at'])

    logger.info("Scan %s port scan done — %d ports across %d hosts", scan_id, total_ports, total)
    return {'ports_found': total_ports}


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
