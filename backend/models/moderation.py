from sqlalchemy import Column, Integer, String, DateTime, Float, ForeignKey, Text, JSON
from sqlalchemy.orm import relationship
from datetime import datetime
from backend.database.base import Base

class ModerationResult(Base):
    __tablename__ = "moderation_results"
    id = Column(Integer, primary_key=True, index=True)
    content_type = Column(String)  # comment / message
    content_id = Column(Integer)
    toxicity_score = Column(Float)
    category = Column(String)
    severity = Column(String)
    confidence = Column(Float)
    created_at = Column(DateTime, default=datetime.utcnow)
    comment = relationship("Comment", back_populates="moderation", foreign_keys=[content_id],
                           primaryjoin="and_(ModerationResult.content_type=='comment', ModerationResult.content_id==Comment.id)")

class Violation(Base):
    __tablename__ = "violations"
    id = Column(Integer, primary_key=True, index=True)
    user_identifier = Column(String, index=True)
    violation_type = Column(String)
    severity = Column(String)
    timestamp = Column(DateTime, default=datetime.utcnow)

class Alert(Base):
    __tablename__ = "alerts"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    alert_type = Column(String)
    severity = Column(String)
    content_preview = Column(Text, nullable=True)
    status = Column(String, default="unread")
    created_at = Column(DateTime, default=datetime.utcnow)
    user = relationship("User", back_populates="alerts")

class EmergencyReport(Base):
    __tablename__ = "emergency_reports"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    risk_score = Column(Float)
    severity = Column(String)
    report_data = Column(JSON)
    created_at = Column(DateTime, default=datetime.utcnow)
    user = relationship("User", back_populates="emergency_reports")

class EmailLog(Base):
    __tablename__ = "email_logs"
    id = Column(Integer, primary_key=True, index=True)
    recipient = Column(String)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    incident_type = Column(String, nullable=True)
    status = Column(String)
    sent_at = Column(DateTime, default=datetime.utcnow)
