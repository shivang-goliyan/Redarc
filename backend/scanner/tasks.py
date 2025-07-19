import logging
from celery import chain, shared_task
from django.conf import settings
from django.core.cache import cache

logger = logging.getLogger(__name__)

PROGRESS_KEY = 'scan:{scan_id}:progress'

_scan_timeout = getattr(settings, 'SCAN_TIMEOUT', 3600)


@shared_task
def run_scan_pipeline(scan_id: str) -> None:
    """Kick off the full scan pipeline as a Celery chain."""
    pipeline = chain(
        task_discover.si(scan_id),
        task_port_scan.si(scan_id),
        task_fingerprint.si(scan_id),
        task_cve_lookup.si(scan_id),
        task_risk_score.si(scan_id),
        task_complete.si(scan_id),
    )
    pipeline.apply_async()


def _fail_scan(scan_id: str, error: str) -> None:
    from django.utils import timezone
    from .models import Scan
    Scan.objects.filter(pk=scan_id).update(
        status=Scan.Status.FAILED,
        error_message=error,
        completed_at=timezone.now(),
    )
    _ws_send(scan_id, 'scan.failed', {'error': error})


def _set_progress(scan_id: str, phase: str, pct: int, message: str = '') -> None:
    payload = {'phase': phase, 'pct': pct, 'message': message}
    cache.set(PROGRESS_KEY.format(scan_id=scan_id), payload, timeout=3600)
    _ws_send(scan_id, 'scan.progress', payload)


def _ws_send(scan_id: str, msg_type: str, data: dict) -> None:
    """Push a message to the scan's channel group (fire-and-forget)."""
    try:
        from channels.layers import get_channel_layer
        from asgiref.sync import async_to_sync
        layer = get_channel_layer()
        if layer is None:
            return
        async_to_sync(layer.group_send)(
            f'scan_{scan_id}',
            {'type': msg_type, 'data': data},
        )
    except Exception as exc:
        logger.debug("WS broadcast failed for scan %s: %s", scan_id, exc)


@shared_task(bind=True, max_retries=0, time_limit=_scan_timeout)
def task_discover(self, scan_id: str) -> dict:
    """Run host discovery for a scan."""
    from django.utils import timezone
    from .models import Scan, Host, ScanHost
    from .nmap_wrapper import NmapScanner, ScanError

    scan = Scan.objects.select_related('target').get(pk=scan_id)
    scan.status = Scan.Status.RUNNING
    scan.phase = Scan.Phase.DISCOVERY
    scan.started_at = timezone.now()
    scan.celery_task_id = self.request.id
    scan.save(update_fields=['status', 'phase', 'started_at', 'celery_task_id'])

    _set_progress(scan_id, 'discovery', 0, 'Starting host discovery')

    try:
        scanner = NmapScanner(timeout=scan.target.port_range and 300 or 300)
        ips = scanner.discover_hosts(scan.target.target)
    except ScanError as exc:
        _fail_scan(scan_id, str(exc))
        logger.error("Discovery failed for scan %s: %s", scan_id, exc)
        raise
    except Exception as exc:
        _fail_scan(scan_id, f"Unexpected error during discovery: {exc}")
        logger.exception("Discovery crashed for scan %s", scan_id)
        raise

    import ipaddress

    host_count = 0
    for ip in ips:
        host, created = Host.objects.get_or_create(ip_address=ip)
        if created or host.exposure == Host.Exposure.UNKNOWN:
            try:
                addr = ipaddress.ip_address(ip)
                host.exposure = Host.Exposure.INTERNAL if addr.is_private else Host.Exposure.INTERNET
                host.save(update_fields=['exposure'])
            except ValueError:
                pass
        ScanHost.objects.get_or_create(scan=scan, host=host, defaults={'is_up': True})
        host_count += 1

    scan.host_count = host_count
    scan.save(update_fields=['host_count'])
    _set_progress(scan_id, 'discovery', 100, f'Found {host_count} hosts')

    logger.info("Scan %s discovery done — %d hosts", scan_id, host_count)
    return {'hosts_found': host_count}


@shared_task(bind=True, max_retries=0, time_limit=_scan_timeout)
def task_port_scan(self, scan_id: str) -> dict:
    """Scan ports on every host linked to this scan."""
    from .models import Scan, ScanHost, Port
    from .nmap_wrapper import NmapScanner, ScanError

    scan = Scan.objects.select_related('target').get(pk=scan_id)
    scan.phase = Scan.Phase.PORT_SCAN
    scan.save(update_fields=['phase'])

    _set_progress(scan_id, 'port_scan', 0, 'Scanning ports')

    scan_hosts = list(ScanHost.objects.filter(scan=scan).select_related('host'))
    total = len(scan_hosts)

    if not total:
        _set_progress(scan_id, 'port_scan', 100, 'No hosts to scan')
        return {'ports_found': 0}

    from .models import Host as HostModel

    scanner = NmapScanner()
    port_range = scan.target.port_range or '1-1000'
    total_ports = 0

    for idx, sh in enumerate(scan_hosts):
        ip = str(sh.host.ip_address)
        try:
            host_result = scanner.scan_ports(ip, port_range)
        except ScanError as exc:
            logger.warning("Port scan failed for %s in scan %s: %s", ip, scan_id, exc)
            sh.is_up = False
            sh.save(update_fields=['is_up'])
            continue

        # update host with OS and hostname from nmap
        update_fields = []
        if host_result.os_guess and not sh.host.os_guess:
            sh.host.os_guess = host_result.os_guess
            update_fields.append('os_guess')
        if host_result.hostname and not sh.host.hostname:
            sh.host.hostname = host_result.hostname
            update_fields.append('hostname')
        if update_fields:
            sh.host.save(update_fields=update_fields)

        for pr in host_result.ports:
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
        _set_progress(scan_id, 'port_scan', pct, f'Scanned {idx + 1}/{total} hosts')

    scan.port_count = total_ports
    scan.save(update_fields=['port_count'])

    logger.info("Scan %s port scan done — %d ports across %d hosts", scan_id, total_ports, total)
    return {'ports_found': total_ports}


@shared_task(bind=True, max_retries=0, time_limit=_scan_timeout)
def task_fingerprint(self, scan_id: str) -> dict:
    """Run fingerprint engine on all open ports for a scan."""
    import asyncio
    from .models import Scan, ScanHost, Port, ServiceFingerprint
    from .fingerprint import FingerprintEngine

    scan = Scan.objects.get(pk=scan_id)
    scan.phase = Scan.Phase.FINGERPRINT
    scan.save(update_fields=['phase'])
    _set_progress(scan_id, 'fingerprint', 0, 'Identifying services')

    engine = FingerprintEngine()

    scan_hosts = list(
        ScanHost.objects.filter(scan=scan, is_up=True).select_related('host')
    )
    total_hosts = len(scan_hosts)
    total_fingerprints = 0

    for idx, sh in enumerate(scan_hosts):
        ip = str(sh.host.ip_address)
        ports = list(
            Port.objects.filter(scan_host=sh, state='open')
            .values('id', 'port_number', 'protocol', 'nmap_service')
        )

        for p in ports:
            try:
                fp = asyncio.run(engine.fingerprint_port(
                    ip, p['port_number'], nmap_hint=p['nmap_service']
                ))
            except Exception as exc:
                logger.debug("Fingerprint probe error on %s:%d — %s", ip, p['port_number'], exc)
                continue

            if fp is None:
                continue

            ServiceFingerprint.objects.update_or_create(
                port_id=p['id'],
                defaults={
                    'service_name': fp.service_name,
                    'service_version': fp.service_version,
                    'confidence': fp.confidence,
                    'probe_type': fp.probe_type,
                    'raw_response': fp.raw_response[:2048] if fp.raw_response else '',
                    'cpe_string': fp.cpe_string,
                },
            )
            total_fingerprints += 1

        if total_hosts:
            pct = int(((idx + 1) / total_hosts) * 100)
            _set_progress(scan_id, 'fingerprint', pct, f'Fingerprinted {idx + 1}/{total_hosts} hosts')

    logger.info("Scan %s fingerprint done — %d services identified", scan_id, total_fingerprints)
    return {'fingerprints': total_fingerprints}


@shared_task(bind=True, max_retries=0, time_limit=_scan_timeout)
def task_cve_lookup(self, scan_id: str) -> dict:
    """Match fingerprints to CVEs for all hosts in a scan."""
    from .models import Scan, ScanHost, ServiceFingerprint
    from .cve_matcher import create_host_cve_records

    scan = Scan.objects.get(pk=scan_id)
    scan.phase = Scan.Phase.CVE_LOOKUP
    scan.save(update_fields=['phase'])
    _set_progress(scan_id, 'cve_lookup', 0, 'Matching CVEs')

    scan_hosts = list(
        ScanHost.objects.filter(scan=scan, is_up=True).select_related('host')
    )
    total_hosts = len(scan_hosts)
    total_matches = 0

    for idx, sh in enumerate(scan_hosts):
        fingerprints = ServiceFingerprint.objects.filter(
            port__scan_host=sh,
            cpe_string__isnull=False,
        ).exclude(cpe_string='')

        for fp in fingerprints:
            try:
                total_matches += create_host_cve_records(fp)
            except Exception as exc:
                logger.warning("CVE lookup failed for fingerprint %s: %s", fp.id, exc)

        if total_hosts:
            pct = int(((idx + 1) / total_hosts) * 100)
            _set_progress(scan_id, 'cve_lookup', pct, f'Checked {idx + 1}/{total_hosts} hosts')

    logger.info("Scan %s CVE lookup done — %d matches", scan_id, total_matches)
    return {'cve_matches': total_matches}


@shared_task(bind=True, max_retries=0, time_limit=_scan_timeout)
def task_risk_score(self, scan_id: str) -> dict:
    """Calculate Bayesian risk scores for every host in a scan."""
    from django.utils import timezone
    from .models import Scan, ScanHost, RiskScore
    from .risk_model import score_host_for_scan

    scan = Scan.objects.get(pk=scan_id)
    scan.phase = Scan.Phase.RISK_SCORING
    scan.save(update_fields=['phase'])
    _set_progress(scan_id, 'risk_scoring', 0, 'Calculating risk scores')

    scan_hosts = list(
        ScanHost.objects.filter(scan=scan, is_up=True).select_related('host')
    )
    total = len(scan_hosts)
    scored = 0

    for idx, sh in enumerate(scan_hosts):
        try:
            assessment = score_host_for_scan(sh.host, scan)
            RiskScore.objects.create(
                host=sh.host,
                scan=scan,
                score=assessment.score,
                p_exploitable=assessment.p_exploitable,
                p_impact=assessment.p_impact,
                factors=assessment.factors,
                prior_score=assessment.prior_score,
                scored_at=timezone.now(),
            )
            scored += 1
        except Exception as exc:
            logger.warning("Risk scoring failed for host %s: %s", sh.host.ip_address, exc)

        if total:
            pct = int(((idx + 1) / total) * 100)
            _set_progress(scan_id, 'risk_scoring', pct, f'Scored {idx + 1}/{total} hosts')

    logger.info("Scan %s risk scoring done \u2014 %d hosts scored", scan_id, scored)
    return {'hosts_scored': scored}


@shared_task(bind=True, max_retries=0)
def task_complete(self, scan_id: str) -> dict:
    """Finalize scan — update counts and mark completed."""
    from django.utils import timezone
    from .models import Scan, ScanHost, Port

    scan = Scan.objects.get(pk=scan_id)

    host_count = ScanHost.objects.filter(scan=scan, is_up=True).count()
    port_count = Port.objects.filter(scan_host__scan=scan, state='open').count()

    duration = None
    if scan.started_at:
        duration = int((timezone.now() - scan.started_at).total_seconds())

    scan.host_count = host_count
    scan.port_count = port_count
    scan.status = Scan.Status.COMPLETED
    scan.completed_at = timezone.now()
    scan.save(update_fields=['host_count', 'port_count', 'status', 'completed_at'])

    _set_progress(scan_id, 'complete', 100, 'Scan finished')

    _ws_send(scan_id, 'scan.completed', {
        'host_count': host_count,
        'port_count': port_count,
        'duration_seconds': duration,
    })

    logger.info("Scan %s completed — %d hosts, %d open ports", scan_id, host_count, port_count)
    return {'host_count': host_count, 'port_count': port_count}


@shared_task
def sync_nvd_cves() -> dict[str, int]:
    """Daily NVD sync — incremental if we have existing data, full otherwise."""
    import asyncio
    from .models import CVE
    from .cve_sync import NVDSyncClient

    client = NVDSyncClient()

    latest = CVE.objects.order_by('-last_modified').values_list('last_modified', flat=True).first()

    if latest:
        count = asyncio.run(client.sync_incremental(latest))
    else:
        count = asyncio.run(client.sync_full())

    return {'synced': count}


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
