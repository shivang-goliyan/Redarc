from rest_framework import viewsets, status
from rest_framework.decorators import api_view
from rest_framework.response import Response
from .models import ScanTarget, Scan, Host
from .serializers import ScanTargetSerializer, ScanSerializer, HostSerializer


class ScanTargetViewSet(viewsets.ModelViewSet):
    serializer_class = ScanTargetSerializer

    def get_queryset(self):
        return ScanTarget.objects.filter(owner=self.request.user)

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)


class ScanViewSet(viewsets.ModelViewSet):
    serializer_class = ScanSerializer

    def get_queryset(self):
        return Scan.objects.filter(target__owner=self.request.user).select_related('target')


class HostViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = HostSerializer
    queryset = Host.objects.all()


@api_view(['GET'])
def scanner_root(request):
    return Response({
        'targets': '/api/v1/scanner/targets/',
        'scans': '/api/v1/scanner/scans/',
        'hosts': '/api/v1/scanner/hosts/',
    })
