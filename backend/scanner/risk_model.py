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


class BayesianRiskModel:
    """Calculates composite risk scores using a P(exploit) \u00d7 P(impact) framework
    with Bayesian updating from prior scan history."""

    SERVICE_WEIGHTS: dict[str, float] = {
        'database': 0.9,
        'web_app': 0.7,
        'cache': 0.6,
        'mail': 0.5,
        'monitoring': 0.5,
        'static': 0.3,
        'ssh': 0.4,
        'unknown': 0.5,
    }

    def _classify_service(self, service_name: str) -> str:
        if not service_name:
            return 'unknown'
        name = service_name.lower().strip()
        return SERVICE_CLASSIFICATION.get(name, 'unknown')
