from rest_framework import viewsets, mixins
from rest_framework.response import Response

from .filters import ScanFilter
from .models import ScanTarget, Scan, Host
from .serializers import (
    ScanTargetSerializer, ScanTargetDetailSerializer,
    ScanSerializer, ScanDetailSerializer,
    HostSerializer,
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


class HostViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = HostSerializer
    queryset = Host.objects.all()
