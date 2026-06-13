from sqlalchemy.orm import Session
from backend.models.content import Comment, Message, Conversation
from backend.models.moderation import ModerationResult, Violation, Alert
from backend.models.instagram import InstagramAccount
from backend.services.moderation_service import get_moderation_service
from backend.services.severity_service import get_severity_service
from backend.services.offender_tracking_service import get_offender_tracking_service
from backend.services.emergency_service import get_emergency_service, EmergencyAlertPayload
from backend.services.conversation_risk_service import get_conversation_risk_service
from backend.api.websocket import (
    broadcast_new_comment,
    broadcast_new_message,
    broadcast_new_alert,
    broadcast_emergency
)
import logging
from datetime import datetime
from typing import Optional

logger = logging.getLogger(__name__)

class ContentCollectorService:
    """
    Orchestrates all content processing:
    1. Moderation (classify)
    2. Severity assessment
    3. Violation tracking
    4. Emergency escalation
    5. Real-time broadcasting
    """

    async def process_comment(
        self,
        db: Session,
        comment: Comment,
        user_id: int,
        account_username: str
    ) -> None:
        """Process a single comment through the entire moderation pipeline"""
        try:
            logger.info(f"Processing comment from {comment.author}: {comment.content[:50]}")

            # 1. Classify text
            moderation_svc = get_moderation_service()
            classification = moderation_svc.classify_text(comment.content)

            # 2. Get violation history for the author
            offender_svc = get_offender_tracking_service()
            prior_violations = db.query(Violation).filter(
                Violation.user_identifier == comment.author
            ).count()

            last_violation = db.query(Violation).filter(
                Violation.user_identifier == comment.author
            ).order_by(Violation.timestamp.desc()).first()
            days_since = 30
            if last_violation:
                days_since = max(0, (datetime.utcnow() - last_violation.timestamp).days)

            # 3. Assess severity
            severity_svc = get_severity_service()
            severity = severity_svc.assess_severity(
                toxicity_score=classification.toxicity_score,
                is_threat="threat" in classification.category.lower(),
                prior_violations=prior_violations,
                days_since_last_violation=days_since,
                category=classification.category
            )

            # 4. Save moderation result
            moderation_result = ModerationResult(
                content_type="comment",
                content_id=comment.id,
                toxicity_score=classification.toxicity_score,
                category=classification.category,
                severity=severity.level,
                confidence=classification.confidence
            )
            db.add(moderation_result)
            db.commit()

            # 5. Record violation and create alerts if toxic
            if severity.level != "safe":
                # Record violation
                offender_svc.record_violation(
                    db,
                    user_identifier=comment.author,
                    violation_type=classification.category,
                    severity=severity.level
                )

                # Create Alert in DB
                alert = Alert(
                    user_id=user_id,
                    alert_type=f"comment_{classification.category}",
                    severity=severity.level,
                    content_preview=comment.content[:200]
                )
                db.add(alert)
                db.commit()
                db.refresh(alert)

                # Broadcast alert event
                await broadcast_new_alert(
                    user_id=user_id,
                    alert_id=alert.id,
                    alert_type=alert.alert_type,
                    severity=severity.level,
                    content_preview=alert.content_preview
                )

                # 6. Check for emergency escalation
                if severity.level == "critical" and severity.score >= 80:
                    emergency_svc = get_emergency_service()
                    offender_profile = offender_svc.calculate_offender_profile(db, comment.author)

                    # Send emergency alert email (handles cooldown internally)
                    emergency_payload = EmergencyAlertPayload(
                        user_id=user_id,
                        incident_type=classification.category,
                        severity=severity.level,
                        severity_score=severity.score,
                        content_preview=comment.content[:100],
                        violator_identifier=comment.author,
                        violator_violation_count=offender_profile.total_violations
                    )
                    emergency_svc.send_emergency_alert(db, emergency_payload)

                    # Broadcast emergency triggered event
                    await broadcast_emergency(
                        user_id=user_id,
                        incident_type=classification.category,
                        severity_score=severity.score,
                        violator=comment.author,
                        violation_count=offender_profile.total_violations
                    )

            # 7. Broadcast comment event (always)
            await broadcast_new_comment(
                user_id=user_id,
                post_id=comment.post_id,
                author=comment.author,
                content=comment.content,
                toxicity_score=classification.toxicity_score
            )

        except Exception as e:
            logger.error(f"Error processing comment {comment.id}: {str(e)}")
            db.rollback()

    async def process_message(
        self,
        db: Session,
        message: Message,
        user_id: int,
        account_username: str
    ) -> None:
        """Process a single message through the entire moderation pipeline"""
        try:
            logger.info(f"Processing message from {message.sender} in conversation {message.conversation_id}")

            # 1. Classify text
            moderation_svc = get_moderation_service()
            classification = moderation_svc.classify_text(message.content)

            # Update conversation metadata
            convo = db.query(Conversation).filter(Conversation.id == message.conversation_id).first()
            if convo:
                convo.message_count += 1
                db.commit()

            # We only assess/track violations for messages sent by the external participant (not the monitored user)
            is_external_sender = message.sender.lower() != account_username.lower()

            if is_external_sender:
                # 2. Get violation history
                offender_svc = get_offender_tracking_service()
                prior_violations = db.query(Violation).filter(
                    Violation.user_identifier == message.sender
                ).count()

                last_violation = db.query(Violation).filter(
                    Violation.user_identifier == message.sender
                ).order_by(Violation.timestamp.desc()).first()
                days_since = 30
                if last_violation:
                    days_since = max(0, (datetime.utcnow() - last_violation.timestamp).days)

                # 3. Assess severity
                severity_svc = get_severity_service()
                severity = severity_svc.assess_severity(
                    toxicity_score=classification.toxicity_score,
                    is_threat="threat" in classification.category.lower(),
                    prior_violations=prior_violations,
                    days_since_last_violation=days_since,
                    category=classification.category
                )

                # 4. Save moderation result
                moderation_result = ModerationResult(
                    content_type="message",
                    content_id=message.id,
                    toxicity_score=classification.toxicity_score,
                    category=classification.category,
                    severity=severity.level,
                    confidence=classification.confidence
                )
                db.add(moderation_result)
                
                if severity.level != "safe" and convo:
                    convo.flagged_count += 1
                
                db.commit()

                # 5. Record violation and trigger alert if toxic
                if severity.level != "safe":
                    offender_svc.record_violation(
                        db,
                        user_identifier=message.sender,
                        violation_type=classification.category,
                        severity=severity.level
                    )

                    # Create alert
                    alert = Alert(
                        user_id=user_id,
                        alert_type=f"message_{classification.category}",
                        severity=severity.level,
                        content_preview=message.content[:200]
                    )
                    db.add(alert)
                    db.commit()
                    db.refresh(alert)

                    # Broadcast alert
                    await broadcast_new_alert(
                        user_id=user_id,
                        alert_id=alert.id,
                        alert_type=alert.alert_type,
                        severity=severity.level,
                        content_preview=alert.content_preview
                    )

                    # 6. Recalculate and update conversation risk score
                    risk_svc = get_conversation_risk_service()
                    risk_svc.update_conversation_risk_score(db, message.conversation_id)

                    # 7. Check for emergency escalation
                    if severity.level == "critical" and severity.score >= 80:
                        emergency_svc = get_emergency_service()
                        offender_profile = offender_svc.calculate_offender_profile(db, message.sender)

                        # Send emergency alert email
                        emergency_payload = EmergencyAlertPayload(
                            user_id=user_id,
                            incident_type=classification.category,
                            severity=severity.level,
                            severity_score=severity.score,
                            content_preview=message.content[:100],
                            violator_identifier=message.sender,
                            violator_violation_count=offender_profile.total_violations
                        )
                        emergency_svc.send_emergency_alert(db, emergency_payload)

                        # Broadcast emergency triggered event
                        await broadcast_emergency(
                            user_id=user_id,
                            incident_type=classification.category,
                            severity_score=severity.score,
                            violator=message.sender,
                            violation_count=offender_profile.total_violations
                        )
            else:
                # Still record classification for outgoing message as safe
                moderation_result = ModerationResult(
                    content_type="message",
                    content_id=message.id,
                    toxicity_score=classification.toxicity_score,
                    category="safe",
                    severity="safe",
                    confidence=1.0
                )
                db.add(moderation_result)
                db.commit()

            # 8. Broadcast message event (always)
            await broadcast_new_message(
                user_id=user_id,
                conversation_id=message.conversation_id,
                sender=message.sender,
                content=message.content,
                toxicity_score=classification.toxicity_score
            )

        except Exception as e:
            logger.error(f"Error processing message {message.id}: {str(e)}")
            db.rollback()


# Global Singleton
_collector_service: Optional[ContentCollectorService] = None

def get_collector_service() -> ContentCollectorService:
    global _collector_service
    if _collector_service is None:
        _collector_service = ContentCollectorService()
    return _collector_service
