import logging
from typing import Optional
from pydantic import BaseModel
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, timedelta

from backend.models.content import Conversation, Message
from backend.models.moderation import ModerationResult

logger = logging.getLogger(__name__)


class ConversationRiskMetrics(BaseModel):
    """Risk metrics for a conversation"""
    conversation_id: int
    participant: str
    total_messages: int
    flagged_messages: int
    flagged_percentage: float  # 0-100
    average_toxicity: float  # 0-1
    max_toxicity: float  # 0-1
    risk_score: float  # 0-100
    risk_level: str  # safe / moderate / high / critical
    last_message_at: Optional[datetime]


class ConversationRiskService:
    """
    Calculates conversation-level risk metrics.
    
    For each conversation:
    1. Count total messages
    2. Count flagged messages (toxicity_score > 0.5)
    3. Calculate flagged percentage
    4. Calculate average and max toxicity
    5. Compute risk score = (flagged_pct * 40) + (avg_toxicity * 60)
    """

    def calculate_conversation_risk(
        self,
        db: Session,
        conversation_id: int
    ) -> ConversationRiskMetrics:
        """
        Calculate risk metrics for a conversation.
        """
        # Get conversation
        conversation = db.query(Conversation).filter(
            Conversation.id == conversation_id
        ).first()

        if not conversation:
            raise ValueError(f"Conversation {conversation_id} not found")

        # Get all messages in conversation
        messages = db.query(Message).filter(
            Message.conversation_id == conversation_id
        ).all()

        total_messages = len(messages)

        if total_messages == 0:
            return ConversationRiskMetrics(
                conversation_id=conversation_id,
                participant=conversation.participant,
                total_messages=0,
                flagged_messages=0,
                flagged_percentage=0.0,
                average_toxicity=0.0,
                max_toxicity=0.0,
                risk_score=0.0,
                risk_level="safe",
                last_message_at=None
            )

        # Get moderation results for messages
        moderation_results = db.query(ModerationResult).filter(
            ModerationResult.content_type == "message",
            ModerationResult.content_id.in_([m.id for m in messages])
        ).all()

        # Create lookup dict
        moderation_by_content = {
            mr.content_id: mr for mr in moderation_results
        }

        # Calculate metrics
        toxicity_scores = []
        flagged_count = 0

        for message in messages:
            moderation = moderation_by_content.get(message.id)
            if moderation:
                toxicity_scores.append(moderation.toxicity_score)
                if moderation.toxicity_score > 0.5:
                    flagged_count += 1

        # Calculate averages
        average_toxicity = (
            sum(toxicity_scores) / len(toxicity_scores)
            if toxicity_scores
            else 0.0
        )
        max_toxicity = (
            max(toxicity_scores)
            if toxicity_scores
            else 0.0
        )
        flagged_percentage = (flagged_count / total_messages * 100) if total_messages > 0 else 0.0

        # Compute risk score: 40% flagged %, 60% avg toxicity
        risk_score = (flagged_percentage * 0.40 / 100.0) + (average_toxicity * 0.60)
        risk_score = min(risk_score * 100, 100.0)  # Scale to 0-100

        # Determine risk level
        if risk_score >= 75:
            risk_level = "critical"
        elif risk_score >= 50:
            risk_level = "high"
        elif risk_score >= 25:
            risk_level = "moderate"
        else:
            risk_level = "safe"

        # Get last message timestamp
        last_message = db.query(Message).filter(
            Message.conversation_id == conversation_id
        ).order_by(Message.timestamp.desc()).first()

        return ConversationRiskMetrics(
            conversation_id=conversation_id,
            participant=conversation.participant,
            total_messages=total_messages,
            flagged_messages=flagged_count,
            flagged_percentage=round(flagged_percentage, 1),
            average_toxicity=round(average_toxicity, 3),
            max_toxicity=round(max_toxicity, 3),
            risk_score=round(risk_score, 1),
            risk_level=risk_level,
            last_message_at=last_message.timestamp if last_message else None
        )

    def bulk_calculate_risks(
        self,
        db: Session,
        user_id: int
    ) -> list[ConversationRiskMetrics]:
        """
        Calculate risk for all conversations for a user.
        """
        # Get all conversations for user's Instagram accounts
        from backend.models.instagram import InstagramAccount
        from backend.models.content import Conversation

        account_ids = db.query(InstagramAccount.id).filter(
            InstagramAccount.user_id == user_id
        ).all()

        conversations = db.query(Conversation).all()

        risks = []
        for conversation in conversations:
            try:
                risk_metrics = self.calculate_conversation_risk(db, conversation.id)
                risks.append(risk_metrics)
            except Exception as e:
                logger.error(f"Error calculating risk for conversation {conversation.id}: {str(e)}")

        return sorted(risks, key=lambda r: r.risk_score, reverse=True)

    def update_conversation_risk_score(
        self,
        db: Session,
        conversation_id: int
    ) -> None:
        """
        Update conversation's risk_score field in DB.
        """
        metrics = self.calculate_conversation_risk(db, conversation_id)

        conversation = db.query(Conversation).filter(
            Conversation.id == conversation_id
        ).first()

        if conversation:
            conversation.risk_score = metrics.risk_score
            conversation.flagged_count = metrics.flagged_messages
            conversation.message_count = metrics.total_messages
            db.commit()


# Global instance
_conversation_risk_service: Optional[ConversationRiskService] = None


def get_conversation_risk_service() -> ConversationRiskService:
    """Get or create global conversation risk service"""
    global _conversation_risk_service
    if _conversation_risk_service is None:
        _conversation_risk_service = ConversationRiskService()
    return _conversation_risk_service
