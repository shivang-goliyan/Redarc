from rest_framework import serializers
from .models import (
    ScanTarget, Scan, Host, ScanHost, Port,
    ServiceFingerprint, CVE,
)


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


class ScanHostSerializer(serializers.ModelSerializer):
    host_ip = serializers.IPAddressField(source='host.ip_address', read_only=True)
    host_name = serializers.CharField(source='host.hostname', read_only=True)

    class Meta:
        model = ScanHost
        fields = ['id', 'scan', 'host', 'host_ip', 'host_name', 'is_up', 'scan_time']
        read_only_fields = ['id', 'scan_time']


class PortSerializer(serializers.ModelSerializer):
    class Meta:
        model = Port
        fields = ['id', 'scan_host', 'port_number', 'protocol', 'state', 'nmap_service', 'created_at']
        read_only_fields = ['id', 'created_at']


class ServiceFingerprintSerializer(serializers.ModelSerializer):
    class Meta:
        model = ServiceFingerprint
        fields = [
            'id', 'port', 'service_name', 'service_version',
            'confidence', 'probe_type', 'raw_response', 'cpe_string', 'created_at',
        ]
        read_only_fields = ['id', 'created_at']


class CVESerializer(serializers.ModelSerializer):
    class Meta:
        model = CVE
        fields = [
            'id', 'description', 'cvss_v3_score', 'cvss_v3_vector',
            'severity', 'exploit_available', 'patch_available',
            'cpe_matches', 'published_at', 'last_modified', 'synced_at',
        ]
        read_only_fields = ['id', 'synced_at']
