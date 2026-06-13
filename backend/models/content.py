from sqlalchemy import Column, Integer, String, DateTime, Float, ForeignKey, Text, JSON
from sqlalchemy.orm import relationship
from datetime import datetime
from backend.database.base import Base

class Comment(Base):
    __tablename__ = "comments"
    id = Column(Integer, primary_key=True, index=True)
    post_id = Column(Integer, ForeignKey("posts.id"))
    author = Column(String)
    content = Column(Text)
    timestamp = Column(DateTime, default=datetime.utcnow)
    post = relationship("Post", back_populates="comments")
    moderation = relationship("ModerationResult", back_populates="comment", uselist=False,
                              primaryjoin="and_(ModerationResult.content_type=='comment', foreign(ModerationResult.content_id)==Comment.id)")

class Message(Base):
    __tablename__ = "messages"
    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey("conversations.id"))
    sender = Column(String)
    receiver = Column(String)
    content = Column(Text)
    timestamp = Column(DateTime, default=datetime.utcnow)
    conversation = relationship("Conversation", back_populates="messages")

class Conversation(Base):
    __tablename__ = "conversations"
    id = Column(Integer, primary_key=True, index=True)
    participant = Column(String)
    risk_score = Column(Float, default=0.0)
    message_count = Column(Integer, default=0)
    flagged_count = Column(Integer, default=0)
    messages = relationship("Message", back_populates="conversation")
