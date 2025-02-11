from rest_framework import viewsets, mixins
from rest_framework.decorators import action
from rest_framework.response import Response

from .filters import ScanFilter
from .models import ScanTarget, Scan, Host, ScanHost, Port, HostCVE
from .serializers import (
    ScanTargetSerializer, ScanTargetDetailSerializer,
    ScanSerializer, ScanDetailSerializer,
    HostDetailSerializer, HostUpdateSerializer,
    PortWithFingerprintSerializer, HostCVEDetailSerializer,
)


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


class ScanViewSet(viewsets.ReadOnlyModelViewSet):
    filterset_class = ScanFilter

    def get_queryset(self):
        return Scan.objects.filter(
            target__owner=self.request.user,
        ).select_related('target')

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return ScanDetailSerializer
        return ScanSerializer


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
