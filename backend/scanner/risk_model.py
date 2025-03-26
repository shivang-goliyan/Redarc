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
