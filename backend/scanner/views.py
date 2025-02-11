from rest_framework import viewsets, mixins
from rest_framework.response import Response

from .filters import ScanFilter
from .models import ScanTarget, Scan, Host
from .serializers import (
    ScanTargetSerializer, ScanTargetDetailSerializer,
    ScanSerializer, ScanDetailSerializer,
    HostDetailSerializer, HostUpdateSerializer,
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
