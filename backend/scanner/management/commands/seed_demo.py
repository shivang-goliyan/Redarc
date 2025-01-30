import random
from datetime import timedelta
from django.core.management.base import BaseCommand
from django.utils import timezone
from django.contrib.auth import get_user_model
from scanner.models import (
    ScanTarget, Scan, Host, ScanHost, Port,
    ServiceFingerprint, CVE, HostCVE, RiskScore,
)

User = get_user_model()

# service defs: (port, proto, nmap_svc, name, version, cpe, probe)
SERVICES = [
    (80, 'tcp', 'http', 'nginx', '1.24.0', 'cpe:/a:f5:nginx:1.24.0', 'banner'),
    (443, 'tcp', 'https', 'nginx', '1.24.0', 'cpe:/a:f5:nginx:1.24.0', 'banner'),
    (22, 'tcp', 'ssh', 'OpenSSH', '8.9p1', 'cpe:/a:openbsd:openssh:8.9p1', 'banner'),
    (3306, 'tcp', 'mysql', 'MySQL', '8.0.35', 'cpe:/a:oracle:mysql:8.0.35', 'probe'),
    (6379, 'tcp', 'redis', 'Redis', '7.2.3', 'cpe:/a:redis:redis:7.2.3', 'probe'),
    (8080, 'tcp', 'http-proxy', 'Apache httpd', '2.4.58', 'cpe:/a:apache:http_server:2.4.58', 'banner'),
    (5432, 'tcp', 'postgresql', 'PostgreSQL', '16.1', 'cpe:/a:postgresql:postgresql:16.1', 'probe'),
    (25, 'tcp', 'smtp', 'Postfix', None, None, 'banner'),
    (53, 'udp', 'domain', 'dnsmasq', '2.89', 'cpe:/a:thekelleys:dnsmasq:2.89', 'probe'),
    (9090, 'tcp', 'http', 'Prometheus', '2.48.0', None, 'probe'),
]

CVES = [
    ('CVE-2023-44487', 'HTTP/2 rapid reset attack', 7.5, 'CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:N/I:N/A:H', 'HIGH', True, True,
     ['cpe:/a:f5:nginx', 'cpe:/a:apache:http_server']),
    ('CVE-2023-38408', 'OpenSSH PKCS#11 remote code execution', 9.8, 'CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H', 'CRITICAL', True, False,
     ['cpe:/a:openbsd:openssh']),
    ('CVE-2023-22008', 'MySQL server optimizer vulnerability', 4.9, 'CVSS:3.1/AV:N/AC:L/PR:H/UI:N/S:U/C:N/I:N/A:H', 'MEDIUM', False, True,
     ['cpe:/a:oracle:mysql']),
    ('CVE-2023-45145', 'Redis unix socket race condition', 3.6, 'CVSS:3.1/AV:L/AC:H/PR:L/UI:N/S:U/C:L/I:L/A:N', 'LOW', False, True,
     ['cpe:/a:redis:redis']),
    ('CVE-2023-31122', 'Apache mod_macro out-of-bounds read', 7.5, 'CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N', 'HIGH', False, True,
     ['cpe:/a:apache:http_server']),
    ('CVE-2023-5868', 'PostgreSQL aggregate function memory disclosure', 4.3, 'CVSS:3.1/AV:N/AC:L/PR:L/UI:N/S:U/C:L/I:N/A:N', 'MEDIUM', False, True,
     ['cpe:/a:postgresql:postgresql']),
    ('CVE-2023-28432', 'MinIO information disclosure', 7.5, 'CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N', 'HIGH', True, True,
     ['cpe:/a:minio:minio']),
    ('CVE-2023-50164', 'Apache Struts path traversal', 9.8, 'CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H', 'CRITICAL', True, False,
     ['cpe:/a:apache:struts']),
]


class Command(BaseCommand):
    help = 'Seed database with demo scan data'

    def handle(self, *args, **options):
        if Scan.objects.exists():
            self.stdout.write(self.style.WARNING('Data already exists, skipping seed'))
            return

        # TODO: wire up seeding steps
        self.stdout.write(self.style.SUCCESS('Done'))
