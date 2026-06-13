from sqlalchemy import Column, Integer, String, DateTime, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime
from backend.database.base import Base

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    password_hash = Column(String, nullable=False)
    instagram_username = Column(String, nullable=True)
    emergency_contact_email = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    instagram_accounts = relationship("InstagramAccount", back_populates="user")
    alerts = relationship("Alert", back_populates="user")
    emergency_reports = relationship("EmergencyReport", back_populates="user")
