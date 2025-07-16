from datetime import timedelta

from django.core.cache import cache
from django.db import connection
from django.db.models import Subquery, OuterRef, Avg, Prefetch
from django.utils import timezone
from rest_framework import viewsets, mixins, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.views import APIView

from .filters import ScanFilter
from .models import (
    ScanTarget, Scan, Host, ScanHost, Port,
    HostCVE, RiskScore,
)
from .serializers import (
    ScanTargetSerializer, ScanTargetDetailSerializer,
    ScanCreateSerializer, ScanSerializer, ScanDetailSerializer,
    HostDetailSerializer, HostUpdateSerializer,
    PortWithFingerprintSerializer, HostCVEDetailSerializer,
)


def _load_scan_snapshot(scan):
    """Build {ip: {host_id, hostname, ports, cves, risk_score}} for diffing."""
    scan_hosts = (
        ScanHost.objects
        .filter(scan=scan, is_up=True)
        .select_related('host')
        .prefetch_related(
            Prefetch(
                'ports',
                queryset=Port.objects.select_related('fingerprint')
                    .prefetch_related('fingerprint__cve_matches'),
            ),
        )
    )

    risk_map = dict(
        RiskScore.objects.filter(scan=scan).values_list('host_id', 'score')
    )

    snapshot = {}
    for sh in scan_hosts:
        ip = str(sh.host.ip_address)
        ports = {}
        cves = set()

        for port in sh.ports.all():
            if port.state != 'open':
                continue
            fp = getattr(port, 'fingerprint', None)
            ports[(port.port_number, port.protocol)] = {
                'port_number': port.port_number,
                'protocol': port.protocol,
                'service_name': fp.service_name if fp else None,
                'service_version': fp.service_version if fp else None,
            }
            if fp:
                for hcve in fp.cve_matches.all():
                    cves.add(hcve.cve_id)

        snapshot[ip] = {
            'host_id': str(sh.host.id),
            'hostname': sh.host.hostname,
            'ports': ports,
            'cves': cves,
            'risk_score': risk_map.get(sh.host_id),
        }

    return snapshot


class ScanTargetViewSet(
    mixins.CreateModelMixin,
    mixins.RetrieveModelMixin,
    mixins.ListModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    search_fields = ['name', 'target']

    def get_queryset(self):
        return ScanTarget.objects.filter(owner=self.request.user)

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return ScanTargetDetailSerializer
        return ScanTargetSerializer

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)


class ScanViewSet(
    mixins.CreateModelMixin,
    mixins.RetrieveModelMixin,
    mixins.ListModelMixin,
    viewsets.GenericViewSet,
):
    filterset_class = ScanFilter

    def get_queryset(self):
        return Scan.objects.filter(
            target__owner=self.request.user,
        ).select_related('target')

    def get_serializer_class(self):
        if self.action == 'create':
            return ScanCreateSerializer
        if self.action == 'retrieve':
            return ScanDetailSerializer
        return ScanSerializer

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        target = serializer.validated_data['target']

        if target.owner != request.user:
            return Response(
                {'detail': 'Target not found'},
                status=status.HTTP_404_NOT_FOUND,
            )

        # TODO: add per-user rate limiting — 5 scans/hour max
        active = Scan.objects.filter(
            target=target,
            status__in=[Scan.Status.PENDING, Scan.Status.RUNNING],
        ).exists()
        if active:
            return Response(
                {'detail': 'Target already has an active scan'},
                status=status.HTTP_409_CONFLICT,
            )

        scan = serializer.save()

        from .tasks import run_scan_pipeline
        run_scan_pipeline.delay(str(scan.id))

        return Response(
            ScanSerializer(scan).data,
            status=status.HTTP_201_CREATED,
        )

    @action(detail=True, methods=['get'])
    def progress(self, request, pk=None):
        scan = self.get_object()
        data = cache.get(f'scan:{scan.id}:progress')
        if not data:
            data = {
                'phase': scan.phase or '',
                'pct': scan.progress,
                'message': '',
            }
        return Response(data)

    @action(detail=False, methods=['get'])
    def compare(self, request):
        scan_a_id = request.query_params.get('scan_a')
        scan_b_id = request.query_params.get('scan_b')

        if not scan_a_id or not scan_b_id:
            return Response(
                {'detail': 'Both scan_a and scan_b params required'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        qs = self.get_queryset()
        try:
            scan_a = qs.get(id=scan_a_id)
            scan_b = qs.get(id=scan_b_id)
        except Scan.DoesNotExist:
            return Response(
                {'detail': 'Scan not found'},
                status=status.HTTP_404_NOT_FOUND,
            )

        if scan_a.status != Scan.Status.COMPLETED or scan_b.status != Scan.Status.COMPLETED:
            return Response(
                {'detail': 'Both scans must be completed'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if scan_a.target_id != scan_b.target_id:
            return Response(
                {'detail': 'Scans must target the same network'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        snap_a = _load_scan_snapshot(scan_a)
        snap_b = _load_scan_snapshot(scan_b)

        ips_a = set(snap_a.keys())
        ips_b = set(snap_b.keys())

        hosts_added = [
            {'ip_address': ip, 'hostname': snap_b[ip]['hostname'], 'host_id': snap_b[ip]['host_id']}
            for ip in sorted(ips_b - ips_a)
        ]
        hosts_removed = [
            {'ip_address': ip, 'hostname': snap_a[ip]['hostname'], 'host_id': snap_a[ip]['host_id']}
            for ip in sorted(ips_a - ips_b)
        ]

        changes = []
        total_ports_opened = 0
        total_ports_closed = 0
        total_new_cves = 0
        total_resolved_cves = 0

        for ip in sorted(ips_a & ips_b):
            a = snap_a[ip]
            b = snap_b[ip]

            ports_a = set(a['ports'].keys())
            ports_b = set(b['ports'].keys())

            opened = []
            for key in sorted(ports_b - ports_a):
                p = b['ports'][key]
                svc = p['service_name'] or ''
                if p['service_version']:
                    svc += f"/{p['service_version']}"
                opened.append({
                    'port': p['port_number'],
                    'protocol': p['protocol'],
                    'service': svc or None,
                })

            closed = []
            for key in sorted(ports_a - ports_b):
                p = a['ports'][key]
                closed.append({'port': p['port_number'], 'protocol': p['protocol']})

            version_changes = []
            for key in sorted(ports_a & ports_b):
                pa = a['ports'][key]
                pb = b['ports'][key]
                if pa['service_version'] != pb['service_version']:
                    version_changes.append({
                        'port': pa['port_number'],
                        'protocol': pa['protocol'],
                        'service': pa['service_name'] or pb['service_name'],
                        'old_version': pa['service_version'],
                        'new_version': pb['service_version'],
                    })

            new_cves = sorted(b['cves'] - a['cves'])
            resolved_cves = sorted(a['cves'] - b['cves'])

            risk_a = a['risk_score']
            risk_b = b['risk_score']
            host_risk_delta = None
            if risk_a is not None and risk_b is not None:
                host_risk_delta = round(risk_b - risk_a, 1)

            if opened or closed or version_changes or new_cves or resolved_cves:
                changes.append({
                    'ip_address': ip,
                    'hostname': b['hostname'],
                    'host_id': b['host_id'],
                    'ports_opened': opened,
                    'ports_closed': closed,
                    'version_changes': version_changes,
                    'new_cves': new_cves,
                    'resolved_cves': resolved_cves,
                    'risk_delta': host_risk_delta,
                })

            total_ports_opened += len(opened)
            total_ports_closed += len(closed)
            total_new_cves += len(new_cves)
            total_resolved_cves += len(resolved_cves)

        scores_a = [v['risk_score'] for v in snap_a.values() if v['risk_score'] is not None]
        scores_b = [v['risk_score'] for v in snap_b.values() if v['risk_score'] is not None]
        avg_a = sum(scores_a) / len(scores_a) if scores_a else 0
        avg_b = sum(scores_b) / len(scores_b) if scores_b else 0

        return Response({
            'scan_a': {'id': str(scan_a.id), 'name': scan_a.name, 'created_at': scan_a.created_at},
            'scan_b': {'id': str(scan_b.id), 'name': scan_b.name, 'created_at': scan_b.created_at},
            'summary': {
                'hosts_added': len(hosts_added),
                'hosts_removed': len(hosts_removed),
                'ports_opened': total_ports_opened,
                'ports_closed': total_ports_closed,
                'new_cves': total_new_cves,
                'resolved_cves': total_resolved_cves,
                'risk_delta': round(avg_b - avg_a, 1),
            },
            'hosts_added': hosts_added,
            'hosts_removed': hosts_removed,
            'changes': changes,
        })


class HostViewSet(
    mixins.RetrieveModelMixin,
    mixins.UpdateModelMixin,
    viewsets.GenericViewSet,
):
    queryset = Host.objects.all()
    http_method_names = ['get', 'patch', 'head', 'options']

    def get_serializer_class(self):
        if self.action == 'partial_update':
            return HostUpdateSerializer
        return HostDetailSerializer

    @action(detail=True, methods=['get'])
    def ports(self, request, pk=None):
        host = self.get_object()
        scan_id = request.query_params.get('scan_id')

        if scan_id:
            scan_host = ScanHost.objects.filter(
                host=host, scan_id=scan_id,
            ).first()
        else:
            scan_host = host.scan_hosts.order_by('-scan_time').first()

        if not scan_host:
            return Response([])

        ports = Port.objects.filter(
            scan_host=scan_host,
        ).select_related('fingerprint')
        serializer = PortWithFingerprintSerializer(ports, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['get'])
    def cves(self, request, pk=None):
        host = self.get_object()
        scan_host = host.scan_hosts.order_by('-scan_time').first()

        if not scan_host:
            return Response([])

        host_cves = HostCVE.objects.filter(
            fingerprint__port__scan_host=scan_host,
        ).select_related('cve', 'fingerprint__port')
        serializer = HostCVEDetailSerializer(host_cves, many=True)
        return Response(serializer.data)

    @action(detail=True, methods=['get'], url_path='risk-history')
    def risk_history(self, request, pk=None):
        host = self.get_object()
        try:
            days = min(int(request.query_params.get('days', 30)), 365)
        except (ValueError, TypeError):
            days = 30

        cutoff = timezone.now() - timedelta(days=days)

        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT
                    time_bucket('1 day', scored_at) AS period,
                    AVG(score),
                    MAX(score),
                    MIN(score)
                FROM scanner_riskscore
                WHERE host_id = %(host_id)s
                  AND scored_at > %(cutoff)s
                GROUP BY 1
                ORDER BY 1
            """, {'host_id': str(host.id), 'cutoff': cutoff})

            results = []
            for row in cursor.fetchall():
                results.append({
                    'period': row[0].isoformat() if row[0] else None,
                    'avg_score': round(row[1], 1) if row[1] else 0,
                    'max_score': round(row[2], 1) if row[2] else 0,
                    'min_score': round(row[3], 1) if row[3] else 0,
                })

        return Response(results)


class DashboardSummaryView(APIView):
    def get(self, request):
        user_scans = Scan.objects.filter(target__owner=request.user)
        user_host_ids = (
            ScanHost.objects
            .filter(scan__in=user_scans)
            .values_list('host_id', flat=True)
            .distinct()
        )

        total_hosts = user_host_ids.count()
        total_scans = user_scans.filter(status=Scan.Status.COMPLETED).count()
        total_cves = (
            HostCVE.objects
            .filter(fingerprint__port__scan_host__scan__in=user_scans)
            .values('cve_id')
            .distinct()
            .count()
        )

        latest_score_sq = (
            RiskScore.objects
            .filter(host=OuterRef('pk'), scan__target__owner=request.user)
            .order_by('-scored_at')
            .values('score')[:1]
        )

        hosts_scored = (
            Host.objects
            .filter(id__in=user_host_ids)
            .annotate(latest_score=Subquery(latest_score_sq))
            .filter(latest_score__isnull=False)
        )

        avg_risk = hosts_scored.aggregate(avg=Avg('latest_score'))['avg'] or 0.0

        return Response({
            'total_hosts': total_hosts,
            'total_scans': total_scans,
            'total_cves': total_cves,
            'avg_risk_score': round(avg_risk, 1),
            'risk_distribution': {
                'low': hosts_scored.filter(latest_score__lt=25).count(),
                'medium': hosts_scored.filter(latest_score__gte=25, latest_score__lt=50).count(),
                'high': hosts_scored.filter(latest_score__gte=50, latest_score__lt=75).count(),
                'critical': hosts_scored.filter(latest_score__gte=75).count(),
            },
        })


class DashboardRiskTrendView(APIView):
    ALLOWED_BUCKETS = frozenset({'1 hour', '6 hours', '12 hours', '1 day', '7 days'})

    def get(self, request):
        try:
            days = min(int(request.query_params.get('days', 30)), 365)
        except (ValueError, TypeError):
            days = 30

        bucket = request.query_params.get('bucket', '1 day')
        if bucket not in self.ALLOWED_BUCKETS:
            bucket = '1 day'

        cutoff = timezone.now() - timedelta(days=days)

        with connection.cursor() as cursor:
            cursor.execute("""
                SELECT
                    time_bucket(%(bucket)s::interval, rs.scored_at) AS period,
                    AVG(rs.score),
                    MAX(rs.score),
                    COUNT(DISTINCT rs.host_id)
                FROM scanner_riskscore rs
                INNER JOIN scanner_scan s ON rs.scan_id = s.id
                INNER JOIN scanner_scantarget st ON s.target_id = st.id
                WHERE rs.scored_at > %(cutoff)s
                  AND st.owner_id = %(owner_id)s
                GROUP BY 1
                ORDER BY 1
            """, {'bucket': bucket, 'cutoff': cutoff, 'owner_id': request.user.id})

            results = []
            for row in cursor.fetchall():
                results.append({
                    'period': row[0].isoformat() if row[0] else None,
                    'avg_score': round(row[1], 1) if row[1] else 0,
                    'max_score': round(row[2], 1) if row[2] else 0,
                    'host_count': row[3],
                })

        return Response(results)


class DashboardTopHostsView(APIView):
    def get(self, request):
        try:
            limit = max(min(int(request.query_params.get('limit', 10)), 50), 1)
        except (ValueError, TypeError):
            limit = 10

        latest_score_sq = (
            RiskScore.objects
            .filter(host=OuterRef('pk'), scan__target__owner=request.user)
            .order_by('-scored_at')
        )

        user_host_ids = (
            ScanHost.objects
            .filter(scan__target__owner=request.user)
            .values_list('host_id', flat=True)
            .distinct()
        )

        hosts = (
            Host.objects
            .filter(id__in=user_host_ids)
            .annotate(
                latest_score=Subquery(latest_score_sq.values('score')[:1]),
                latest_scan_id=Subquery(latest_score_sq.values('scan_id')[:1]),
            )
            .filter(latest_score__isnull=False)
            .order_by('-latest_score')[:limit]
        )

        results = []
        for h in hosts:
            top_cve = (
                HostCVE.objects
                .filter(
                    fingerprint__port__scan_host__host=h,
                    fingerprint__port__scan_host__scan_id=h.latest_scan_id,
                )
                .select_related('cve')
                .order_by('-cve__cvss_v3_score')
                .first()
            )

            open_ports = Port.objects.filter(
                scan_host__host=h,
                scan_host__scan_id=h.latest_scan_id,
                state='open',
            ).count()

            results.append({
                'host_id': str(h.id),
                'ip_address': str(h.ip_address),
                'hostname': h.hostname,
                'risk_score': round(h.latest_score, 1),
                'open_port_count': open_ports,
                'top_cve': {
                    'id': top_cve.cve_id,
                    'cvss_v3_score': top_cve.cve.cvss_v3_score,
                    'description': top_cve.cve.description[:200],
                } if top_cve else None,
            })

        return Response(results)
