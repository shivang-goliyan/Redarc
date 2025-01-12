from django.contrib import admin
from .models import ScanTarget, Scan, Host, ScanHost, Port, ServiceFingerprint, CVE, HostCVE, RiskScore

admin.site.register(ScanTarget)
admin.site.register(Scan)
admin.site.register(Host)
admin.site.register(ScanHost)
admin.site.register(Port)
admin.site.register(ServiceFingerprint)
admin.site.register(CVE)
admin.site.register(HostCVE)
admin.site.register(RiskScore)
