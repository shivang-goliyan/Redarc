import logging
from dataclasses import dataclass, field
from typing import Optional

from django.db.models import QuerySet

logger = logging.getLogger(__name__)


@dataclass
class RiskAssessment:
    score: float
    p_exploitable: float
    p_impact: float
    factors: dict
    prior_score: Optional[float] = None


def _clamp(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, value))


SERVICE_CLASSIFICATION: dict[str, str] = {
    'mysql': 'database',
    'mariadb': 'database',
    'postgresql': 'database',
    'postgres': 'database',
    'mongodb': 'database',
    'oracle': 'database',
    'mssql': 'database',
    'nginx': 'web_app',
    'apache': 'web_app',
    'httpd': 'web_app',
    'tomcat': 'web_app',
    'iis': 'web_app',
    'lighttpd': 'web_app',
    'caddy': 'web_app',
    'redis': 'cache',
    'memcached': 'cache',
    'postfix': 'mail',
    'exim': 'mail',
    'dovecot': 'mail',
    'sendmail': 'mail',
    'prometheus': 'monitoring',
    'grafana': 'monitoring',
    'zabbix': 'monitoring',
    'nagios': 'monitoring',
    'openssh': 'ssh',
    'ssh': 'ssh',
    'dropbear': 'ssh',
    'vsftpd': 'static',
    'proftpd': 'static',
    'pure-ftpd': 'static',
}

EXPOSURE_FACTOR: dict[str, float] = {
    'internet': 1.0,
    'internal': 0.5,
    'unknown': 0.75,
}
