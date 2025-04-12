import pytest
from dataclasses import dataclass
from typing import Optional

from scanner.risk_model import BayesianRiskModel, RiskAssessment, _clamp


@dataclass
class FakeCVE:
    cvss_v3_score: Optional[float] = 7.5
    exploit_available: bool = False
    patch_available: bool = False


@dataclass
class FakeFingerprint:
    service_name: str = 'nginx'
    service_version: Optional[str] = '1.24.0'


@dataclass
class FakeHost:
    exposure: str = 'internet'
    data_sensitivity: float = 0.8


@dataclass
class FakePrior:
    score: float = 50.0


@pytest.fixture
def model():
    return BayesianRiskModel()


class TestClamp:
    def test_clamp_within_range(self):
        assert _clamp(0.5, 0.0, 1.0) == 0.5

    def test_clamp_above(self):
        assert _clamp(1.5, 0.0, 1.0) == 1.0

    def test_clamp_below(self):
        assert _clamp(-0.3, 0.0, 1.0) == 0.0


class TestClassifyService:
    def test_known_services(self, model):
        assert model._classify_service('nginx') == 'web_app'
        assert model._classify_service('MySQL') == 'database'
        assert model._classify_service('Redis') == 'cache'
        assert model._classify_service('openssh') == 'ssh'
        assert model._classify_service('postfix') == 'mail'
        assert model._classify_service('vsftpd') == 'static'
        assert model._classify_service('prometheus') == 'monitoring'

    def test_unknown_service(self, model):
        assert model._classify_service('weird-thing') == 'unknown'

    def test_empty_service(self, model):
        assert model._classify_service('') == 'unknown'
        assert model._classify_service(None) == 'unknown'


class TestHighRiskHost:
    def test_internet_unpatched_with_exploit(self, model):
        """High-risk scenario"""
        host = FakeHost(exposure='internet', data_sensitivity=0.8)
        fps = [FakeFingerprint(service_name='nginx')]
        cves = [FakeCVE(cvss_v3_score=9.0, exploit_available=True, patch_available=False)]

        result = model.calculate_risk(host, fps, cves, prior=None)

        assert result.score > 70
        assert result.p_exploitable > 0.8


class TestLowRiskHost:
    def test_internal_no_cves(self, model):
        """Low-risk scenario"""
        host = FakeHost(exposure='internal', data_sensitivity=0.3)
        fps = [FakeFingerprint(service_name='redis')]
        cves = []

        result = model.calculate_risk(host, fps, cves, prior=None)

        assert result.score < 20


class TestPatchedReducesRisk:
    def test_patch_lowers_score(self, model):
        host = FakeHost(exposure='internet', data_sensitivity=0.7)
        fps = [FakeFingerprint(service_name='nginx')]

        unpatched = FakeCVE(cvss_v3_score=8.0, exploit_available=True, patch_available=False)
        patched = FakeCVE(cvss_v3_score=8.0, exploit_available=True, patch_available=True)

        score_unpatched = model.calculate_risk(host, fps, [unpatched], prior=None).score
        score_patched = model.calculate_risk(host, fps, [patched], prior=None).score

        assert score_patched < score_unpatched


class TestInternalReducesRisk:
    def test_internal_vs_internet(self, model):
        fps = [FakeFingerprint(service_name='apache')]
        cves = [FakeCVE(cvss_v3_score=7.0)]

        internet_host = FakeHost(exposure='internet', data_sensitivity=0.6)
        internal_host = FakeHost(exposure='internal', data_sensitivity=0.6)

        score_internet = model.calculate_risk(internet_host, fps, cves, prior=None).score
        score_internal = model.calculate_risk(internal_host, fps, cves, prior=None).score

        assert score_internal < score_internet


class TestBayesianUpdate:
    def test_converges_over_scans(self, model):
        """Starting from an outlier prior, scores converge toward the raw value."""
        host = FakeHost(exposure='internet', data_sensitivity=0.7)
        fps = [FakeFingerprint(service_name='nginx')]
        cves = [FakeCVE(cvss_v3_score=7.5, exploit_available=True)]

        # Start with an artificially high prior that differs from raw score
        r1 = model.calculate_risk(host, fps, cves, prior=FakePrior(score=90.0))
        r2 = model.calculate_risk(host, fps, cves, prior=FakePrior(score=r1.score))
        r3 = model.calculate_risk(host, fps, cves, prior=FakePrior(score=r2.score))

        raw = model.calculate_risk(host, fps, cves, prior=None).score

        # Each scan should bring the score closer to the raw equilibrium
        assert abs(r3.score - raw) < abs(r1.score - raw)
        # Deltas should shrink
        delta_12 = abs(r2.score - r1.score)
        delta_23 = abs(r3.score - r2.score)
        assert delta_23 < delta_12

    def test_prior_pulls_score(self, model):
        """A high prior should pull the posterior up from raw score."""
        host = FakeHost(exposure='internal', data_sensitivity=0.3)
        fps = [FakeFingerprint(service_name='redis')]
        cves = []

        raw = model.calculate_risk(host, fps, cves, prior=None)
        with_prior = model.calculate_risk(host, fps, cves, prior=FakePrior(score=80.0))

        assert with_prior.score > raw.score


class TestNoCvesBaseline:
    def test_nonzero_baseline(self, model):
        """Services but no CVEs \u2014 low but non-zero."""
        host = FakeHost(exposure='internet', data_sensitivity=0.5)
        fps = [FakeFingerprint(service_name='nginx')]
        cves = []

        result = model.calculate_risk(host, fps, cves, prior=None)

        assert 0 < result.score < 15
        assert result.p_exploitable == 0.1


class TestDatabaseHigherThanStatic:
    def test_service_weight_ordering(self, model):
        """MySQL should score higher than vsftpd with same CVEs."""
        cves = [FakeCVE(cvss_v3_score=7.0)]
        host = FakeHost(exposure='internet', data_sensitivity=0.7)

        mysql_fps = [FakeFingerprint(service_name='mysql')]
        static_fps = [FakeFingerprint(service_name='vsftpd')]

        mysql_score = model.calculate_risk(host, mysql_fps, cves, prior=None).score
        static_score = model.calculate_risk(host, static_fps, cves, prior=None).score

        assert mysql_score > static_score


class TestFactorBreakdown:
    def test_all_fields_present(self, model):
        host = FakeHost(exposure='internet', data_sensitivity=0.8)
        fps = [FakeFingerprint(service_name='nginx')]
        cves = [FakeCVE(cvss_v3_score=7.5, exploit_available=True)]

        result = model.calculate_risk(host, fps, cves, prior=FakePrior(score=60.0))

        expected_keys = {
            'cvss_base', 'exploit_available', 'patch_available',
            'exposure_multiplier', 'service_type', 'service_weight',
            'data_sensitivity', 'bayesian_prior', 'bayesian_posterior',
        }
        assert set(result.factors.keys()) == expected_keys

    def test_factor_values_correct(self, model):
        host = FakeHost(exposure='internet', data_sensitivity=0.8)
        fps = [FakeFingerprint(service_name='mysql')]
        cves = [FakeCVE(cvss_v3_score=9.0, exploit_available=True, patch_available=False)]

        result = model.calculate_risk(host, fps, cves, prior=None)

        assert result.factors['cvss_base'] == 9.0
        assert result.factors['exploit_available'] is True
        assert result.factors['patch_available'] is False
        assert result.factors['exposure_multiplier'] == 1.0
        assert result.factors['service_type'] == 'database'
        assert result.factors['service_weight'] == 0.9
        assert result.factors['data_sensitivity'] == 0.8
        assert result.factors['bayesian_prior'] is None


class TestEdgeCases:
    def test_no_fingerprints_no_cves(self, model):
        host = FakeHost(exposure='unknown', data_sensitivity=0.5)
        result = model.calculate_risk(host, [], [], prior=None)

        assert result.score == pytest.approx(0.1 * 0.3 * 100, abs=0.01)

    def test_score_clamped_to_100(self, model):
        host = FakeHost(exposure='internet', data_sensitivity=1.0)
        fps = [FakeFingerprint(service_name='mysql')]
        cves = [FakeCVE(cvss_v3_score=10.0, exploit_available=True)]

        result = model.calculate_risk(host, fps, cves, prior=FakePrior(score=99))
        assert result.score <= 100

    def test_score_clamped_to_zero(self, model):
        host = FakeHost(exposure='internal', data_sensitivity=0.0)
        fps = [FakeFingerprint(service_name='vsftpd')]
        cves = []

        result = model.calculate_risk(host, fps, cves, prior=None)
        assert result.score >= 0

    def test_unknown_service_gets_default(self, model):
        host = FakeHost(exposure='internet', data_sensitivity=0.5)
        fps = [FakeFingerprint(service_name='custom-daemon')]
        cves = [FakeCVE(cvss_v3_score=6.0)]

        result = model.calculate_risk(host, fps, cves, prior=None)
        assert result.factors['service_type'] == 'unknown'
        assert result.factors['service_weight'] == 0.5
