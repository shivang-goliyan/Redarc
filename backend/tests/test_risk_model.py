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
