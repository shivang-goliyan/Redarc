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

    def calculate_risk(
        self,
        host,
        fingerprints: list,
        cves: list,
        prior: Optional[object] = None,
    ) -> RiskAssessment:
        p_exploit = self._calc_exploitability(cves, host.exposure)
        p_impact = self._calc_impact(fingerprints, host.data_sensitivity)
        raw_score = p_exploit * p_impact * 100

        if prior is not None:
            score = self._bayesian_update(raw_score, prior.score)
        else:
            score = raw_score

        score = _clamp(score, 0, 100)

        # Build the factor breakdown
        worst_cve = max(cves, key=lambda c: c.cvss_v3_score or 0) if cves else None
        service_category = 'unknown'
        service_weight = self.SERVICE_WEIGHTS['unknown']
        if fingerprints:
            categories = [
                (self._classify_service(fp.service_name), fp)
                for fp in fingerprints
            ]
            best = max(categories, key=lambda x: self.SERVICE_WEIGHTS.get(x[0], 0.5))
            service_category = best[0]
            service_weight = self.SERVICE_WEIGHTS.get(service_category, 0.5)

        factors = self._build_factor_breakdown(
            worst_cve=worst_cve,
            exposure=host.exposure,
            service_category=service_category,
            service_weight=service_weight,
            data_sensitivity=host.data_sensitivity,
            prior_score=prior.score if prior else None,
            posterior_score=score,
        )

        return RiskAssessment(
            score=score,
            p_exploitable=p_exploit,
            p_impact=p_impact,
            factors=factors,
            prior_score=prior.score if prior else None,
        )

    def _calc_exploitability(self, cves: list, exposure: str) -> float:
        """P(exploitable) based on CVE severity, exploit availability, and exposure."""
        if not cves:
            return 0.1

        worst = max(cves, key=lambda c: c.cvss_v3_score or 0)
        base = (worst.cvss_v3_score or 5.0) / 10.0

        if worst.exploit_available:
            base = min(base * 1.5, 1.0)
        if worst.patch_available:
            base *= 0.7

        base *= EXPOSURE_FACTOR.get(exposure, 0.75)

        return _clamp(base, 0.0, 1.0)

    def _calc_impact(self, fingerprints: list, data_sensitivity: float) -> float:
        if not fingerprints:
            return 0.3

        max_weight = max(
            self.SERVICE_WEIGHTS.get(self._classify_service(fp.service_name), 0.5)
            for fp in fingerprints
        )

        return _clamp(max_weight * data_sensitivity * 1.5, 0.0, 1.0)

    def _bayesian_update(self, new_evidence: float, prior: float, weight: float = 0.7) -> float:
        """Weighted combination \u2014 70% new evidence, 30% prior belief."""
        return (weight * new_evidence) + ((1 - weight) * prior)

    def _build_factor_breakdown(
        self,
        worst_cve,
        exposure: str,
        service_category: str,
        service_weight: float,
        data_sensitivity: float,
        prior_score: Optional[float],
        posterior_score: float,
    ) -> dict:
        return {
            'cvss_base': worst_cve.cvss_v3_score if worst_cve else None,
            'exploit_available': worst_cve.exploit_available if worst_cve else False,
            'patch_available': worst_cve.patch_available if worst_cve else False,
            'exposure_multiplier': EXPOSURE_FACTOR.get(exposure, 0.75),
            'service_type': service_category,
            'service_weight': service_weight,
            'data_sensitivity': data_sensitivity,
            'bayesian_prior': prior_score,
            'bayesian_posterior': posterior_score,
        }


def score_host_for_scan(host, scan) -> RiskAssessment:
    """Score a single host within a scan context. Gathers fingerprints,
    CVEs, and prior score, then delegates to BayesianRiskModel."""
    from .models import ServiceFingerprint, HostCVE, RiskScore, ScanHost

    scan_host = ScanHost.objects.filter(scan=scan, host=host).first()
    if not scan_host:
        return RiskAssessment(score=0, p_exploitable=0, p_impact=0, factors={})

    fingerprints = list(
        ServiceFingerprint.objects.filter(port__scan_host=scan_host)
    )

    cve_ids = HostCVE.objects.filter(
        fingerprint__port__scan_host=scan_host,
    ).values_list('cve_id', flat=True)

    from .models import CVE
    cves = list(CVE.objects.filter(pk__in=cve_ids))

    # Get most recent prior score for this host (from any earlier scan)
    prior = (
        RiskScore.objects
        .filter(host=host)
        .exclude(scan=scan)
        .order_by('-scored_at')
        .first()
    )

    model = BayesianRiskModel()
    return model.calculate_risk(host, fingerprints, cves, prior)
