from rest_framework import serializers
from .models import ScanTarget, Scan, Host


class ScanTargetSerializer(serializers.ModelSerializer):
    class Meta:
        model = ScanTarget
        fields = ['id', 'name', 'target', 'port_range', 'notes', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']


class ScanSerializer(serializers.ModelSerializer):
    target_name = serializers.CharField(source='target.name', read_only=True)

    class Meta:
        model = Scan
        fields = [
            'id', 'target', 'target_name', 'name', 'status', 'phase',
            'progress', 'host_count', 'port_count', 'error_message',
            'started_at', 'completed_at', 'created_at',
        ]
        read_only_fields = [
            'id', 'status', 'phase', 'progress', 'host_count',
            'port_count', 'error_message', 'started_at', 'completed_at', 'created_at',
        ]


class HostSerializer(serializers.ModelSerializer):
    class Meta:
        model = Host
        fields = [
            'id', 'ip_address', 'hostname', 'os_guess', 'exposure',
            'data_sensitivity', 'first_seen', 'last_seen',
        ]
        read_only_fields = ['id', 'first_seen', 'last_seen']
