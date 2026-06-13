import logging
from typing import Optional
from pydantic import BaseModel
from datetime import datetime, timedelta
from sqlalchemy.orm import Session

from backend.models.user import User
from backend.models.moderation import EmergencyReport, EmailLog
from backend.core.config import settings
from backend.services.severity_service import SeverityAssessment, SeverityLevel

logger = logging.getLogger(__name__)

# Try to import resend, but make it optional
try:
    import resend
    RESEND_AVAILABLE = True
except ImportError:
    RESEND_AVAILABLE = False
    logger.warning("Resend library not available - email functionality will be mocked")


class EmergencyAlertPayload(BaseModel):
    """Payload for emergency alert"""
    user_id: int
    incident_type: str  # threat, hate_speech, multiple_harassment, etc.
    severity: SeverityLevel
    severity_score: float  # 0-100
    content_preview: str
    violator_identifier: str
    violator_violation_count: int


class EmergencyService:
    """
    Sends emergency alerts via email when critical content is detected.
    
    Features:
    - Uses Resend API for reliable email delivery
    - Enforces 30-minute cooldown per user per incident type
    - Tracks all sent emails in EmailLog
    - Creates EmergencyReport records
    """

    def __init__(self):
        if RESEND_AVAILABLE and settings.RESEND_API_KEY:
            resend.api_key = settings.RESEND_API_KEY

    def should_send_emergency_alert(
        self,
        db: Session,
        user_id: int,
        incident_type: str
    ) -> bool:
        """
        Check if emergency alert should be sent.
        
        Returns False if:
        - Alert for this user+incident_type sent in last 30 minutes
        - User has no emergency_contact_email
        """
        user = db.query(User).filter(User.id == user_id).first()

        if not user or not user.emergency_contact_email:
            return False

        # Check cooldown
        thirty_min_ago = datetime.utcnow() - timedelta(minutes=settings.EMERGENCY_EMAIL_COOLDOWN_MINUTES)

        recent_alert = db.query(EmailLog).filter(
            EmailLog.user_id == user_id,
            EmailLog.incident_type == incident_type,
            EmailLog.sent_at >= thirty_min_ago,
            EmailLog.status == "sent"
        ).first()

        return recent_alert is None

    def send_emergency_alert(
        self,
        db: Session,
        payload: EmergencyAlertPayload
    ) -> bool:
        """
        Send emergency email alert for critical content.
        
        Args:
            payload: Emergency alert information
        
        Returns:
            True if email sent successfully, False otherwise
        """
        user = db.query(User).filter(User.id == payload.user_id).first()

        if not user or not user.emergency_contact_email:
            logger.warning(f"Cannot send alert: user {payload.user_id} has no emergency email")
            return False

        # Check cooldown
        if not self.should_send_emergency_alert(db, payload.user_id, payload.incident_type):
            logger.info(f"Skipping alert for user {payload.user_id}: cooldown active")
            return False

        # Prepare email
        email_subject = f"🚨 CyberShield: {payload.incident_type.upper()} Detected"
        email_html = self._build_email_html(payload, user)

        # Try to send email
        success = False
        error_msg = ""

        try:
            if RESEND_AVAILABLE and settings.RESEND_API_KEY:
                response = resend.Emails.send({
                    "from": "alerts@cybershield.ai",
                    "to": user.emergency_contact_email,
                    "subject": email_subject,
                    "html": email_html
                })
                success = response.get("id") is not None
                if not success:
                    error_msg = str(response.get("error", "Unknown error"))
            else:
                # Mock send for development
                logger.info(f"[MOCK] Would send email to {user.emergency_contact_email}")
                logger.info(f"[MOCK] Subject: {email_subject}")
                success = True

        except Exception as e:
            logger.error(f"Error sending emergency email: {str(e)}")
            error_msg = str(e)

        # Log attempt
        email_log = EmailLog(
            recipient=user.emergency_contact_email,
            user_id=payload.user_id,
            incident_type=payload.incident_type,
            status="sent" if success else "failed"
        )
        db.add(email_log)

        # Create emergency report
        emergency_report = EmergencyReport(
            user_id=payload.user_id,
            risk_score=payload.severity_score,
            severity=payload.severity.value,
            report_data={
                "incident_type": payload.incident_type,
                "violator": payload.violator_identifier,
                "violator_violation_count": payload.violator_violation_count,
                "content_preview": payload.content_preview,
                "email_sent": success,
                "email_error": error_msg
            }
        )
        db.add(emergency_report)
        db.commit()

        if success:
            logger.info(f"Emergency alert sent to {user.emergency_contact_email}")
        else:
            logger.error(f"Failed to send emergency alert: {error_msg}")

        return success

    def _build_email_html(
        self,
        payload: EmergencyAlertPayload,
        user: User
    ) -> str:
        """Build HTML email content"""
        severity_color = {
            SeverityLevel.CRITICAL: "#ff0000",
            SeverityLevel.HIGH: "#ff6b00",
            SeverityLevel.MODERATE: "#ffb300",
            SeverityLevel.SAFE: "#00cc00"
        }.get(payload.severity, "#000000")

        return f"""
        <!DOCTYPE html>
        <html>
        <head>
            <style>
                body {{ font-family: Arial, sans-serif; background-color: #f5f5f5; }}
                .container {{ max-width: 600px; margin: 0 auto; background: white; padding: 20px; border-radius: 8px; }}
                .header {{ border-bottom: 3px solid {severity_color}; padding-bottom: 10px; }}
                .header h1 {{ color: {severity_color}; margin: 0; }}
                .section {{ margin: 20px 0; }}
                .label {{ font-weight: bold; color: #333; }}
                .content {{ background: #f9f9f9; padding: 10px; border-left: 4px solid {severity_color}; margin-top: 8px; }}
                .footer {{ color: #999; font-size: 12px; margin-top: 20px; padding-top: 20px; border-top: 1px solid #eee; }}
                .severity-badge {{ display: inline-block; padding: 6px 12px; background: {severity_color}; color: white; border-radius: 4px; font-weight: bold; }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="header">
                    <h1>🚨 CyberShield Emergency Alert</h1>
                    <span class="severity-badge">{payload.severity.value.upper()}</span>
                </div>

                <div class="section">
                    <p>Hi {user.name},</p>
                    <p>A <strong>{payload.incident_type}</strong> incident has been detected on your monitored Instagram account. Immediate action may be required.</p>
                </div>

                <div class="section">
                    <div class="label">Incident Details:</div>
                    <div class="content">
                        <p><strong>Type:</strong> {payload.incident_type}</p>
                        <p><strong>Severity Score:</strong> {payload.severity_score}/100 ({payload.severity.value.upper()})</p>
                        <p><strong>Violator:</strong> {payload.violator_identifier}</p>
                        <p><strong>Prior Violations:</strong> {payload.violator_violation_count}</p>
                        <p><strong>Content:</strong> {payload.content_preview[:100]}...</p>
                    </div>
                </div>

                <div class="section">
                    <p><strong>Recommended Actions:</strong></p>
                    <ul>
                        <li>Log into CyberShield Dashboard immediately</li>
                        <li>Review the incident in the Emergency Center</li>
                        <li>Consider blocking or reporting the violator</li>
                        <li>Contact platform support if necessary</li>
                    </ul>
                </div>

                <div class="section">
                    <a href="https://cybershield.ai/dashboard/emergency" style="display: inline-block; padding: 12px 24px; background: {severity_color}; color: white; text-decoration: none; border-radius: 4px; font-weight: bold;">View in Dashboard</a>
                </div>

                <div class="footer">
                    <p>This is an automated alert from CyberShield AI.</p>
                    <p>Next alert for this incident type can be sent in 30 minutes.</p>
                </div>
            </div>
        </body>
        </html>
        """


# Global instance
_emergency_service: Optional[EmergencyService] = None


def get_emergency_service() -> EmergencyService:
    """Get or create global emergency service"""
    global _emergency_service
    if _emergency_service is None:
        _emergency_service = EmergencyService()
    return _emergency_service
