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


HOST_PROFILES = [
    # (ip, hostname, os, exposure, sensitivity, services_indices)
    ('192.168.1.1', 'gw-office.local', 'Linux 5.15', 'internal', 0.3, [0, 1, 4]),
    ('192.168.1.10', 'web-prod-01.local', 'Ubuntu 22.04', 'internet', 0.8, [0, 1, 2]),
    ('192.168.1.11', 'web-prod-02.local', 'Ubuntu 22.04', 'internet', 0.8, [0, 1, 2]),
    ('192.168.1.20', 'db-master.local', 'Debian 12', 'internal', 0.95, [3, 6]),
    ('192.168.1.21', 'db-replica.local', 'Debian 12', 'internal', 0.9, [6]),
    ('192.168.1.30', 'cache-01.local', 'Alpine Linux', 'internal', 0.4, [4]),
    ('192.168.1.50', 'monitor.local', 'CentOS 9', 'internal', 0.3, [9, 0]),
    ('10.0.1.5', 'dmz-lb.corp', 'Linux 6.1', 'internet', 0.7, [0, 1, 5]),
    ('10.0.1.10', 'dmz-app-01.corp', 'Ubuntu 22.04', 'internet', 0.85, [0, 1, 2, 5]),
    ('10.0.1.11', 'dmz-app-02.corp', 'Ubuntu 22.04', 'internet', 0.85, [0, 1, 2]),
    ('10.0.1.20', 'dmz-mail.corp', 'Debian 12', 'internet', 0.6, [7, 2]),
    ('10.0.1.30', 'dmz-dns.corp', 'Alpine Linux', 'internal', 0.5, [8]),
    ('10.0.1.40', 'dmz-db.corp', 'Debian 12', 'internal', 0.9, [3, 6]),
    ('192.168.1.100', 'dev-box.local', 'Fedora 39', 'internal', 0.2, [0, 2, 3, 4]),
    ('192.168.1.200', 'printer.local', 'Embedded', 'internal', 0.1, [0]),
]


class Command(BaseCommand):
    help = 'Seed database with demo scan data'

    def handle(self, *args, **options):
        if Scan.objects.exists():
            self.stdout.write(self.style.WARNING('Data already exists, skipping seed'))
            return

        user = self._create_user()
        targets = self._create_targets(user)
        hosts = self._create_hosts()
        cves = self._create_cves()
        scans = self._create_scans(targets)
        self._populate_scan_data(scans, hosts, cves)

        self.stdout.write(self.style.SUCCESS(
            f'Seeded: 1 user, {len(targets)} targets, {len(scans)} scans, '
            f'{len(hosts)} hosts, {CVE.objects.count()} CVEs'
        ))

    def _create_user(self) -> User:
        user, created = User.objects.get_or_create(
            username='admin',
            defaults={'email': 'admin@redarc.local', 'is_staff': True, 'is_superuser': True},
        )
        if created:
            user.set_password('redarc123')
            user.save()
            self.stdout.write(f'  Created user: admin@redarc.local')
        return user

    def _create_targets(self, user: User) -> list[ScanTarget]:
        t1 = ScanTarget.objects.create(
            owner=user, name='Office Network', target='192.168.1.0/24',
            port_range='1-10000', notes='Internal office LAN segment',
        )
        t2 = ScanTarget.objects.create(
            owner=user, name='DMZ', target='10.0.1.0/24',
            port_range='1-65535', notes='Perimeter network',
        )
        return [t1, t2]

    def _create_hosts(self) -> list[Host]:
        now = timezone.now()
        hosts = []
        for i, (ip, hostname, os_guess, exposure, sens, _) in enumerate(HOST_PROFILES):
            first_seen = now - timedelta(days=random.randint(30, 90))
            h = Host(
                ip_address=ip, hostname=hostname, os_guess=os_guess,
                exposure=exposure, data_sensitivity=sens,
            )
            h.save()
            # backdate first_seen via raw update since auto_now_add
            Host.objects.filter(pk=h.pk).update(first_seen=first_seen)
            hosts.append(h)
        return hosts

    def _create_cves(self) -> list[CVE]:
        cve_objs = []
        for cve_id, desc, score, vector, sev, exploit, patch, cpes in CVES:
            obj = CVE.objects.create(
                id=cve_id, description=desc,
                cvss_v3_score=score, cvss_v3_vector=vector,
                severity=sev, exploit_available=exploit, patch_available=patch,
                cpe_matches=cpes,
                published_at=timezone.now() - timedelta(days=random.randint(60, 365)),
                last_modified=timezone.now() - timedelta(days=random.randint(1, 30)),
            )
            cve_objs.append(obj)
        return cve_objs

    def _create_scans(self, targets: list[ScanTarget]) -> list[Scan]:
        now = timezone.now()
        scans = []

        # scan 1: office network, 3 weeks ago
        s1 = Scan.objects.create(
            target=targets[0], name='Weekly office scan',
            status='completed', phase='risk_scoring', progress=100,
            host_count=8, port_count=22,
            started_at=now - timedelta(days=21, hours=2),
            completed_at=now - timedelta(days=21, hours=1, minutes=45),
        )
        Scan.objects.filter(pk=s1.pk).update(created_at=now - timedelta(days=21, hours=2))

        # scan 2: DMZ, 2 weeks ago
        s2 = Scan.objects.create(
            target=targets[1], name='DMZ perimeter check',
            status='completed', phase='risk_scoring', progress=100,
            host_count=6, port_count=18,
            started_at=now - timedelta(days=14, hours=3),
            completed_at=now - timedelta(days=14, hours=2, minutes=40),
        )
        Scan.objects.filter(pk=s2.pk).update(created_at=now - timedelta(days=14, hours=3))

        # scan 3: office again, 1 week ago
        s3 = Scan.objects.create(
            target=targets[0], name='Office rescan',
            status='completed', phase='risk_scoring', progress=100,
            host_count=8, port_count=24,
            started_at=now - timedelta(days=7, hours=1),
            completed_at=now - timedelta(days=7, minutes=45),
        )
        Scan.objects.filter(pk=s3.pk).update(created_at=now - timedelta(days=7, hours=1))

        scans = [s1, s2, s3]
        return scans

    def _populate_scan_data(
        self, scans: list[Scan], hosts: list[Host], cves: list[CVE],
    ) -> None:
        office_hosts = [h for h in hosts if h.ip_address.startswith('192.168.1.')]
        dmz_hosts = [h for h in hosts if h.ip_address.startswith('10.0.1.')]

        scan_host_map = [
            (scans[0], office_hosts),
            (scans[1], dmz_hosts),
            (scans[2], office_hosts),
        ]

        for scan, scan_hosts in scan_host_map:
            for host in scan_hosts:
                sh = ScanHost.objects.create(scan=scan, host=host, is_up=True)
                profile = next(p for p in HOST_PROFILES if p[0] == host.ip_address)
                svc_indices = profile[5]

                for idx in svc_indices:
                    svc = SERVICES[idx]
                    port_num, proto, nmap_svc, svc_name, svc_ver, cpe, probe = svc

                    port = Port.objects.create(
                        scan_host=sh, port_number=port_num,
                        protocol=proto, state='open', nmap_service=nmap_svc,
                    )

                    fp = ServiceFingerprint.objects.create(
                        port=port, service_name=svc_name,
                        service_version=svc_ver,
                        confidence=round(random.uniform(0.75, 0.99), 2),
                        probe_type=probe,
                        cpe_string=cpe,
                    )

                    # match CVEs by CPE prefix
                    if cpe:
                        matching_cves = [
                            c for c in cves
                            if any(cpe.startswith(m) for m in c.cpe_matches)
                        ]
                        for c in matching_cves:
                            HostCVE.objects.create(
                                fingerprint=fp, cve=c,
                                match_confidence=round(random.uniform(0.7, 1.0), 2),
                            )

                # risk score for this host in this scan
                self._score_host(scan, host)

    def _score_host(self, scan: Scan, host: Host) -> None:
        scan_host = ScanHost.objects.get(scan=scan, host=host)
        fingerprints = ServiceFingerprint.objects.filter(port__scan_host=scan_host)
        cve_matches = HostCVE.objects.filter(fingerprint__in=fingerprints)

        max_cvss = 0.0
        exploit_count = 0
        for hc in cve_matches.select_related('cve'):
            if hc.cve.cvss_v3_score and hc.cve.cvss_v3_score > max_cvss:
                max_cvss = hc.cve.cvss_v3_score
            if hc.cve.exploit_available:
                exploit_count += 1

        p_exploit = min(1.0, (max_cvss / 10) * 0.7 + (exploit_count * 0.15))
        p_impact = host.data_sensitivity * (0.8 if host.exposure == 'internet' else 0.5)
        score = round((p_exploit * 0.6 + p_impact * 0.4) * 100, 1)

        # add some noise so repeated scans differ slightly
        noise = random.uniform(-3, 3)
        score = max(0, min(100, score + noise))

        prior = RiskScore.objects.filter(host=host).order_by('-scored_at').first()

        RiskScore.objects.create(
            host=host, scan=scan,
            score=round(score, 1),
            p_exploitable=round(p_exploit, 3),
            p_impact=round(p_impact, 3),
            factors={
                'max_cvss': max_cvss,
                'exploit_count': exploit_count,
                'open_ports': scan_host.ports.count(),
                'exposure': host.exposure,
                'data_sensitivity': host.data_sensitivity,
            },
            prior_score=prior.score if prior else None,
            scored_at=scan.completed_at,
        )
