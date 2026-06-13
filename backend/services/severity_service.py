import logging
from enum import Enum
from pydantic import BaseModel
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class SeverityLevel(str, Enum):
    """Severity classification levels"""
    SAFE = "safe"
    MODERATE = "moderate"
    HIGH = "high"
    CRITICAL = "critical"


class SeverityAssessment(BaseModel):
    """Result of severity assessment"""
    score: float  # 0-100
    level: SeverityLevel
    factors: dict  # Breakdown of contributing factors


class SeverityService:
    """
    Calculates severity score (0-100) and level based on:
    1. Toxicity score (0-1) from moderation model
    2. Threat flag (explicit violence mentions)
    3. Prior violations count (history)
    4. Violation timing (recency)
    
    Scoring algorithm:
    - Toxicity: 40% weight (0-40 points)
    - Threat flag: 30% weight (0-30 points)
    - Prior violations: 20% weight (0-20 points)
    - Recency: 10% weight (0-10 points)
    """

    TOXICITY_WEIGHT = 0.40
    THREAT_WEIGHT = 0.30
    VIOLATIONS_WEIGHT = 0.20
    RECENCY_WEIGHT = 0.10

    # Thresholds for severity levels
    CRITICAL_THRESHOLD = 75
    HIGH_THRESHOLD = 50
    MODERATE_THRESHOLD = 25

    def assess_severity(
        self,
        toxicity_score: float,
        is_threat: bool,
        prior_violations: int,
        days_since_last_violation: int = 30,
        category: str = "toxic"
    ) -> SeverityAssessment:
        """
        Assess severity of content violation.

        Args:
            toxicity_score: 0-1 from moderation model
            is_threat: Whether text contains explicit threats
            prior_violations: Number of prior violations by this user
            days_since_last_violation: Days since last violation (for recency)
            category: Category of violation (threat, harassment, hate_speech, etc.)

        Returns:
            SeverityAssessment with score (0-100) and level
        """
        factors = {}

        # 1. Toxicity contribution (0-40 points)
        toxicity_points = toxicity_score * 40
        factors["toxicity"] = {
            "value": round(toxicity_score, 2),
            "points": round(toxicity_points, 1),
            "weight": self.TOXICITY_WEIGHT
        }

        # 2. Threat flag contribution (0-30 points)
        # Category also affects threat score
        threat_multiplier = 1.0
        if category == "threat":
            threat_multiplier = 1.5  # Boost for explicit threats
        elif category == "hate_speech":
            threat_multiplier = 1.2

        threat_points = (30 if is_threat else 0) * threat_multiplier
        threat_points = min(threat_points, 30)  # Cap at 30
        factors["threat"] = {
            "is_threat": is_threat,
            "category": category,
            "multiplier": threat_multiplier,
            "points": round(threat_points, 1),
            "weight": self.THREAT_WEIGHT
        }

        # 3. Prior violations contribution (0-20 points)
        # Exponential curve: 0 violations = 0 pts, 5+ violations = 20 pts
        violation_ratio = min(prior_violations / 5.0, 1.0)
        violation_points = violation_ratio * 20
        factors["violations"] = {
            "count": prior_violations,
            "points": round(violation_points, 1),
            "weight": self.VIOLATIONS_WEIGHT
        }

        # 4. Recency contribution (0-10 points)
        # Recent violations (< 7 days) add more points
        if days_since_last_violation < 7 and prior_violations > 0:
            recency_ratio = 1.0 - (days_since_last_violation / 7.0)
            recency_points = recency_ratio * 10
        else:
            recency_points = 0
        factors["recency"] = {
            "days_since": days_since_last_violation,
            "points": round(recency_points, 1),
            "weight": self.RECENCY_WEIGHT
        }

        # Calculate weighted total (0-100)
        total_score = (
            toxicity_points +
            threat_points +
            violation_points +
            recency_points
        )

        # Determine level
        if total_score >= self.CRITICAL_THRESHOLD:
            level = SeverityLevel.CRITICAL
        elif total_score >= self.HIGH_THRESHOLD:
            level = SeverityLevel.HIGH
        elif total_score >= self.MODERATE_THRESHOLD:
            level = SeverityLevel.MODERATE
        else:
            level = SeverityLevel.SAFE

        return SeverityAssessment(
            score=round(total_score, 1),
            level=level,
            factors=factors
        )

    def should_escalate_to_emergency(self, severity: SeverityAssessment) -> bool:
        """
        Determine if severity warrants emergency escalation (email alert).
        
        Triggers emergency escalation if:
        - Level is CRITICAL, AND
        - Score >= 80
        """
        return (
            severity.level == SeverityLevel.CRITICAL and
            severity.score >= 80
        )


# Global instance
_severity_service: SeverityService | None = None


def get_severity_service() -> SeverityService:
    """Get or create global severity service"""
    global _severity_service
    if _severity_service is None:
        _severity_service = SeverityService()
    return _severity_service
