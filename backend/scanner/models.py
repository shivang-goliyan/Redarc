import uuid
from django.db import models
from django.conf import settings


class ScanTarget(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='targets')
    name = models.CharField(max_length=255)
    target = models.CharField(max_length=255)
    port_range = models.CharField(max_length=100, default='1-1000')
    notes = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self) -> str:
        return f"{self.name} ({self.target})"


class Scan(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending'
        RUNNING = 'running'
        COMPLETED = 'completed'
        FAILED = 'failed'

    class Phase(models.TextChoices):
        DISCOVERY = 'discovery'
        PORT_SCAN = 'port_scan'
        FINGERPRINT = 'fingerprint'
        CVE_LOOKUP = 'cve_lookup'
        RISK_SCORING = 'risk_scoring'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    target = models.ForeignKey(ScanTarget, on_delete=models.CASCADE, related_name='scans')
    name = models.CharField(max_length=255, blank=True, null=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING)
    phase = models.CharField(max_length=30, choices=Phase.choices, blank=True, null=True)
    progress = models.IntegerField(default=0)
    host_count = models.IntegerField(default=0)
    port_count = models.IntegerField(default=0)
    error_message = models.TextField(blank=True, null=True)
    started_at = models.DateTimeField(blank=True, null=True)
    completed_at = models.DateTimeField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    celery_task_id = models.CharField(max_length=255, blank=True, null=True)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['target', '-created_at']),
            models.Index(fields=['status']),
        ]

    def __str__(self) -> str:
        return f"Scan {self.id} [{self.status}]"


class Host(models.Model):
    class Exposure(models.TextChoices):
        INTERNET = 'internet'
        INTERNAL = 'internal'
        UNKNOWN = 'unknown'

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    ip_address = models.GenericIPAddressField(unique=True)
    hostname = models.CharField(max_length=255, blank=True, null=True)
    os_guess = models.CharField(max_length=255, blank=True, null=True)
    exposure = models.CharField(max_length=20, choices=Exposure.choices, default=Exposure.UNKNOWN)
    data_sensitivity = models.FloatField(default=0.5)
    first_seen = models.DateTimeField(auto_now_add=True)
    last_seen = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-last_seen']

    def __str__(self) -> str:
        return self.hostname or str(self.ip_address)


class ScanHost(models.Model):
    scan = models.ForeignKey(Scan, on_delete=models.CASCADE, related_name='scan_hosts')
    host = models.ForeignKey(Host, on_delete=models.CASCADE, related_name='scan_hosts')
    is_up = models.BooleanField(default=True)
    scan_time = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('scan', 'host')
        indexes = [
            models.Index(fields=['scan']),
        ]


class Port(models.Model):
    scan_host = models.ForeignKey(ScanHost, on_delete=models.CASCADE, related_name='ports')
    port_number = models.IntegerField()
    protocol = models.CharField(max_length=10, default='tcp')
    state = models.CharField(max_length=20)
    nmap_service = models.CharField(max_length=100, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('scan_host', 'port_number', 'protocol')
        indexes = [
            models.Index(fields=['scan_host']),
        ]

    def __str__(self) -> str:
        return f"{self.port_number}/{self.protocol} ({self.state})"


class ServiceFingerprint(models.Model):
    port = models.OneToOneField(Port, on_delete=models.CASCADE, related_name='fingerprint')
    service_name = models.CharField(max_length=100)
    service_version = models.CharField(max_length=100, blank=True, null=True)
    confidence = models.FloatField()
    probe_type = models.CharField(max_length=50)
    raw_response = models.TextField(blank=True, null=True)
    cpe_string = models.CharField(max_length=255, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(fields=['service_name', 'service_version']),
            models.Index(fields=['cpe_string']),
        ]

    def __str__(self) -> str:
        return f"{self.service_name} {self.service_version or '?'} ({self.confidence:.0%})"


class CVE(models.Model):
    id = models.CharField(max_length=20, primary_key=True)
    description = models.TextField()
    cvss_v3_score = models.FloatField(blank=True, null=True)
    cvss_v3_vector = models.CharField(max_length=100, blank=True, null=True)
    severity = models.CharField(max_length=20, blank=True, null=True)
    exploit_available = models.BooleanField(default=False)
    patch_available = models.BooleanField(default=False)
    cpe_matches = models.JSONField(default=list)
    published_at = models.DateTimeField(blank=True, null=True)
    last_modified = models.DateTimeField(blank=True, null=True)
    synced_at = models.DateTimeField(auto_now=True)

    class Meta:
        indexes = [
            models.Index(fields=['cvss_v3_score']),
            models.Index(fields=['severity']),
        ]
        verbose_name = 'CVE'
        verbose_name_plural = 'CVEs'

    def __str__(self) -> str:
        return self.id


class HostCVE(models.Model):
    fingerprint = models.ForeignKey(ServiceFingerprint, on_delete=models.CASCADE, related_name='cve_matches')
    cve = models.ForeignKey(CVE, on_delete=models.CASCADE, related_name='host_matches')
    match_confidence = models.FloatField(default=1.0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('fingerprint', 'cve')
        indexes = [
            models.Index(fields=['fingerprint']),
        ]


class RiskScore(models.Model):
    """TimescaleDB hypertable — partitioned by scored_at."""
    host = models.ForeignKey(Host, on_delete=models.CASCADE, related_name='risk_scores')
    scan = models.ForeignKey(Scan, on_delete=models.CASCADE, related_name='risk_scores')
    score = models.FloatField()
    p_exploitable = models.FloatField()
    p_impact = models.FloatField()
    factors = models.JSONField()
    prior_score = models.FloatField(blank=True, null=True)
    scored_at = models.DateTimeField()

    class Meta:
        indexes = [
            models.Index(fields=['host', '-scored_at']),
        ]

    def __str__(self) -> str:
        return f"Risk {self.host}: {self.score:.1f}"
