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
