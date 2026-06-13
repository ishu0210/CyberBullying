import logging
from typing import Optional
from pydantic import BaseModel
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, timedelta

from backend.models.moderation import Violation, ModerationResult, Alert
from backend.models.content import Comment, Message

logger = logging.getLogger(__name__)


class OffenderLevel(str):
    """Offender classification levels"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class OffenderProfile(BaseModel):
    """Profile of an offender"""
    user_identifier: str  # Instagram username or ID
    total_violations: int
    recent_violations: int  # Last 30 days
    offender_level: str  # low / medium / high / critical
    average_severity: float  # 0-100
    worst_incident_severity: float  # 0-100
    last_violation_at: Optional[datetime]
    violation_types: dict  # Category -> count
    is_active_threat: bool  # True if critical violations recently


class OffenderTrackingService:
    """
    Tracks violations per Instagram username and assigns offender level.
    
    Offender levels based on:
    - Total violations (historical)
    - Recent violations (30 days)
    - Average severity of violations
    - Time since last violation
    
    Low: 1-3 violations, avg severity < 40
    Medium: 4-7 violations, avg severity 40-60
    High: 8+ violations, avg severity 60-80
    Critical: Any with severity > 80 OR 3+ critical incidents
    """

    def calculate_offender_profile(
        self,
        db: Session,
        user_identifier: str
    ) -> OffenderProfile:
        """
        Calculate offender profile for a user.
        
        Args:
            db: Database session
            user_identifier: Instagram username
        
        Returns:
            OffenderProfile with level and metrics
        """
        # Get all violations for this user
        violations = db.query(Violation).filter(
            Violation.user_identifier == user_identifier
        ).all()

        total_violations = len(violations)

        # Get recent violations (last 30 days)
        thirty_days_ago = datetime.utcnow() - timedelta(days=30)
        recent_violations = db.query(Violation).filter(
            Violation.user_identifier == user_identifier,
            Violation.timestamp >= thirty_days_ago
        ).all()

        recent_count = len(recent_violations)

        if total_violations == 0:
            return OffenderProfile(
                user_identifier=user_identifier,
                total_violations=0,
                recent_violations=0,
                offender_level=OffenderLevel.LOW,
                average_severity=0.0,
                worst_incident_severity=0.0,
                last_violation_at=None,
                violation_types={},
                is_active_threat=False
            )

        # Calculate severity metrics
        severity_levels_map = {
            "safe": 0,
            "moderate": 25,
            "high": 60,
            "critical": 95
        }

        severities = [
            severity_levels_map.get(v.severity.lower(), 0)
            for v in violations
        ]

        average_severity = sum(severities) / len(severities)
        worst_severity = max(severities)

        # Count critical incidents
        critical_incidents = sum(
            1 for s in severities if s >= 80
        )

        # Count violation types
        violation_types = {}
        for violation in violations:
            vtype = violation.violation_type or "unknown"
            violation_types[vtype] = violation_types.get(vtype, 0) + 1

        # Get last violation timestamp
        last_violation = db.query(Violation).filter(
            Violation.user_identifier == user_identifier
        ).order_by(Violation.timestamp.desc()).first()

        # Determine offender level
        offender_level = self._assign_offender_level(
            total_violations,
            recent_count,
            average_severity,
            worst_severity,
            critical_incidents
        )

        # Check if active threat (critical violation in last 7 days)
        seven_days_ago = datetime.utcnow() - timedelta(days=7)
        is_active_threat = db.query(Violation).filter(
            Violation.user_identifier == user_identifier,
            Violation.severity == "critical",
            Violation.timestamp >= seven_days_ago
        ).first() is not None

        return OffenderProfile(
            user_identifier=user_identifier,
            total_violations=total_violations,
            recent_violations=recent_count,
            offender_level=offender_level,
            average_severity=round(average_severity, 1),
            worst_incident_severity=round(worst_severity, 1),
            last_violation_at=last_violation.timestamp if last_violation else None,
            violation_types=violation_types,
            is_active_threat=is_active_threat
        )

    def _assign_offender_level(
        self,
        total_violations: int,
        recent_violations: int,
        average_severity: float,
        worst_severity: float,
        critical_incidents: int
    ) -> str:
        """
        Assign offender level based on multiple factors.
        
        Critical: Any worst > 80 OR 3+ critical incidents
        High: 8+ violations OR (avg > 60 AND 3+ recent)
        Medium: 4-7 violations OR (avg > 40 AND 2+ recent)
        Low: 1-3 violations AND avg < 40
        """
        # Check critical first (highest priority)
        if worst_severity > 80 or critical_incidents >= 3:
            return OffenderLevel.CRITICAL

        # Check high
        if total_violations >= 8 or (average_severity > 60 and recent_violations >= 3):
            return OffenderLevel.HIGH

        # Check medium
        if total_violations >= 4 or (average_severity > 40 and recent_violations >= 2):
            return OffenderLevel.MEDIUM

        # Default to low
        return OffenderLevel.LOW

    def get_top_offenders(
        self,
        db: Session,
        limit: int = 10,
        min_violations: int = 1
    ) -> list[OffenderProfile]:
        """
        Get top offenders ranked by violation count and severity.
        """
        # Get all unique user identifiers with violations
        identifiers = db.query(
            Violation.user_identifier
        ).distinct().all()

        profiles = []
        for (identifier,) in identifiers:
            profile = self.calculate_offender_profile(db, identifier)
            if profile.total_violations >= min_violations:
                profiles.append(profile)

        # Sort by severity (critical > high > medium > low), then by count
        severity_order = {
            OffenderLevel.CRITICAL: 4,
            OffenderLevel.HIGH: 3,
            OffenderLevel.MEDIUM: 2,
            OffenderLevel.LOW: 1
        }

        profiles.sort(
            key=lambda p: (
                severity_order.get(p.offender_level, 0),
                p.total_violations,
                p.average_severity
            ),
            reverse=True
        )

        return profiles[:limit]

    def record_violation(
        self,
        db: Session,
        user_identifier: str,
        violation_type: str,
        severity: str,
        comment_id: Optional[int] = None,
        message_id: Optional[int] = None
    ) -> Violation:
        """
        Record a violation for a user.
        
        Args:
            user_identifier: Instagram username
            violation_type: Type of violation (harassment, hate_speech, etc.)
            severity: Severity level (safe, moderate, high, critical)
            comment_id: Associated comment ID (optional)
            message_id: Associated message ID (optional)
        
        Returns:
            Newly created Violation record
        """
        violation = Violation(
            user_identifier=user_identifier,
            violation_type=violation_type,
            severity=severity
        )
        db.add(violation)
        db.commit()
        db.refresh(violation)

        logger.info(f"Violation recorded for {user_identifier}: {violation_type} ({severity})")

        return violation


# Global instance
_offender_tracking_service: Optional[OffenderTrackingService] = None


def get_offender_tracking_service() -> OffenderTrackingService:
    """Get or create global offender tracking service"""
    global _offender_tracking_service
    if _offender_tracking_service is None:
        _offender_tracking_service = OffenderTrackingService()
    return _offender_tracking_service
