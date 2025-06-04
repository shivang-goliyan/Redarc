import ipaddress
import re

from rest_framework import serializers
from .models import (
    ScanTarget, Scan, Host, ScanHost, Port,
    ServiceFingerprint, CVE, HostCVE, RiskScore,
)

_HOSTNAME_RE = re.compile(
    r'^(?!-)[A-Za-z0-9-]{1,63}(?<!-)(\.[A-Za-z0-9-]{1,63})*$'
)


class ScanTargetSerializer(serializers.ModelSerializer):
    class Meta:
        model = ScanTarget
        fields = ['id', 'name', 'target', 'port_range', 'notes', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']

    def validate_target(self, value: str) -> str:
        try:
            ipaddress.ip_address(value)
            return value
        except ValueError:
            pass

        try:
            ipaddress.ip_network(value, strict=False)
            return value
        except ValueError:
            pass

        if _HOSTNAME_RE.match(value):
            return value

        raise serializers.ValidationError(
            "Must be a valid IP address, CIDR range, or hostname"
        )


class ScanSummarySerializer(serializers.ModelSerializer):
    class Meta:
        model = Scan
        fields = ['id', 'status', 'host_count', 'port_count', 'created_at']
        read_only_fields = fields


class ScanTargetDetailSerializer(serializers.ModelSerializer):
    recent_scans = serializers.SerializerMethodField()

    class Meta:
        model = ScanTarget
        fields = ['id', 'name', 'target', 'port_range', 'notes', 'recent_scans', 'created_at', 'updated_at']
        read_only_fields = ['id', 'created_at', 'updated_at']

    def get_recent_scans(self, obj: ScanTarget) -> list:
        scans = obj.scans.all()[:5]
        return ScanSummarySerializer(scans, many=True).data


class ScanCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Scan
        fields = ['target', 'name']


class ScanSerializer(serializers.ModelSerializer):
    target_name = serializers.CharField(source='target.name', read_only=True)
    ws_channel = serializers.SerializerMethodField()

    class Meta:
        model = Scan
        fields = [
            'id', 'target', 'target_name', 'name', 'status', 'phase',
            'progress', 'host_count', 'port_count', 'error_message',
            'started_at', 'completed_at', 'created_at', 'ws_channel',
        ]
        read_only_fields = fields

    def get_ws_channel(self, obj: Scan) -> str:
        return f'scan.{obj.id}'


class ScanHostSummarySerializer(serializers.ModelSerializer):
    host_id = serializers.UUIDField(source='host.id')
    ip_address = serializers.IPAddressField(source='host.ip_address')
    hostname = serializers.CharField(source='host.hostname', allow_null=True)
    port_count = serializers.SerializerMethodField()
    risk_score = serializers.SerializerMethodField()
    cve_count = serializers.SerializerMethodField()

    class Meta:
        model = ScanHost
        fields = ['host_id', 'ip_address', 'hostname', 'is_up', 'port_count', 'risk_score', 'cve_count']

    def get_port_count(self, obj: ScanHost) -> int:
        return obj.ports.count()

    def get_risk_score(self, obj: ScanHost):
        score = RiskScore.objects.filter(
            host=obj.host, scan=obj.scan,
        ).values_list('score', flat=True).first()
        return round(score, 1) if score is not None else None

    def get_cve_count(self, obj: ScanHost) -> int:
        return HostCVE.objects.filter(
            fingerprint__port__scan_host=obj,
        ).count()


class ScanDetailSerializer(serializers.ModelSerializer):
    target_name = serializers.CharField(source='target.name', read_only=True)
    hosts = serializers.SerializerMethodField()

    class Meta:
        model = Scan
        fields = [
            'id', 'target', 'target_name', 'name', 'status', 'phase',
            'progress', 'host_count', 'port_count', 'error_message',
            'started_at', 'completed_at', 'created_at', 'hosts',
        ]
        read_only_fields = fields

    def get_hosts(self, obj: Scan) -> list:
        scan_hosts = obj.scan_hosts.select_related('host').prefetch_related('ports')
        return ScanHostSummarySerializer(scan_hosts, many=True).data


class RiskScoreSerializer(serializers.ModelSerializer):
    host_ip = serializers.IPAddressField(source='host.ip_address', read_only=True)

    class Meta:
        model = RiskScore
        fields = [
            'id', 'host', 'host_ip', 'scan', 'score',
            'p_exploitable', 'p_impact', 'factors', 'prior_score', 'scored_at',
        ]
        read_only_fields = ['id']


class HostSerializer(serializers.ModelSerializer):
    class Meta:
        model = Host
        fields = [
            'id', 'ip_address', 'hostname', 'os_guess', 'exposure',
            'data_sensitivity', 'first_seen', 'last_seen',
        ]
        read_only_fields = ['id', 'first_seen', 'last_seen']


class HostDetailSerializer(serializers.ModelSerializer):
    latest_risk_score = serializers.SerializerMethodField()

    class Meta:
        model = Host
        fields = [
            'id', 'ip_address', 'hostname', 'os_guess', 'exposure',
            'data_sensitivity', 'first_seen', 'last_seen', 'latest_risk_score',
        ]
        read_only_fields = ['id', 'ip_address', 'hostname', 'os_guess', 'first_seen', 'last_seen']

    def get_latest_risk_score(self, obj: Host):
        score = obj.risk_scores.order_by('-scored_at').first()
        if not score:
            return None
        return RiskScoreSerializer(score).data


class HostUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Host
        fields = ['exposure', 'data_sensitivity']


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
            'id', 'service_name', 'service_version',
            'confidence', 'probe_type', 'cpe_string', 'created_at',
        ]
        read_only_fields = ['id', 'created_at']


class PortWithFingerprintSerializer(serializers.ModelSerializer):
    fingerprint = ServiceFingerprintSerializer(read_only=True)

    class Meta:
        model = Port
        fields = ['id', 'port_number', 'protocol', 'state', 'nmap_service', 'fingerprint', 'created_at']
        read_only_fields = ['id', 'created_at']


class CVESerializer(serializers.ModelSerializer):
    class Meta:
        model = CVE
        fields = [
            'id', 'description', 'cvss_v3_score', 'cvss_v3_vector',
            'severity', 'exploit_available', 'patch_available',
            'published_at', 'last_modified',
        ]


class HostCVEDetailSerializer(serializers.ModelSerializer):
    cve = CVESerializer(read_only=True)
    port_number = serializers.IntegerField(source='fingerprint.port.port_number', read_only=True)
    service_name = serializers.CharField(source='fingerprint.service_name', read_only=True)

    class Meta:
        model = HostCVE
        fields = ['id', 'cve', 'port_number', 'service_name', 'match_confidence', 'created_at']
        read_only_fields = fields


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


class HostCVESerializer(serializers.ModelSerializer):
    cve_id = serializers.CharField(source='cve.id', read_only=True)
    cvss_score = serializers.FloatField(source='cve.cvss_v3_score', read_only=True)

    class Meta:
        model = HostCVE
        fields = ['id', 'fingerprint', 'cve', 'cve_id', 'cvss_score', 'match_confidence', 'created_at']
        read_only_fields = ['id', 'created_at']
