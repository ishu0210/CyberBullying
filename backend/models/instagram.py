from sqlalchemy import Column, Integer, String, DateTime, Boolean, ForeignKey, Text
from sqlalchemy.orm import relationship
from datetime import datetime
from backend.database.base import Base

class InstagramAccount(Base):
    __tablename__ = "instagram_accounts"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    account_username = Column(String, nullable=False)
    password_encrypted = Column(String, nullable=True)
    monitoring_status = Column(String, default="stopped")  # stopped/running
    session_started_at = Column(DateTime, nullable=True)
    user = relationship("User", back_populates="instagram_accounts")
    posts = relationship("Post", back_populates="account")

class Post(Base):
    __tablename__ = "posts"
    id = Column(Integer, primary_key=True, index=True)
    instagram_post_id = Column(String, unique=True, index=True)
    account_id = Column(Integer, ForeignKey("instagram_accounts.id"))
    post_url = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)
    account = relationship("InstagramAccount", back_populates="posts")
    comments = relationship("Comment", back_populates="post")
