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
