from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from pydantic import BaseModel
from datetime import datetime, timedelta
from backend.database.base import get_db
from backend.api.auth.routes import get_current_user
from backend.models.user import User
from backend.models.instagram import InstagramAccount
from backend.models.content import Comment, Message, Conversation
from backend.core.security import encrypt, decrypt
from backend.core.config import settings
from backend.services.scraper_service import start_scraping, stop_scraping, get_scraper_status
import logging

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/monitor", tags=["monitoring"])


class MonitorStartRequest(BaseModel):
    """Request to start monitoring an Instagram account"""
    account_username: str
    password: str


class MonitorStatusResponse(BaseModel):
    """Current monitoring status for an Instagram account"""
    account_username: str
    monitoring_status: str  # stopped / running
    session_started_at: datetime | None
    elapsed_minutes: int | None
    session_expires_at: datetime | None
    posts_scraped: int
    comments_collected: int
    messages_collected: int

    class Config:
        from_attributes = True


@router.post("/start")
def monitor_start(
    req: MonitorStartRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    bg_tasks: BackgroundTasks = BackgroundTasks()
) -> dict:
    """
    POST /monitor/start
    
    1. Save encrypted Instagram credentials (account_username, password_encrypted)
    2. Update monitoring_status = "running"
    3. Set session_started_at = now
    4. Launch Playwright scraper in background thread
    5. Return {success, message, data: {account_username, status, session_started_at}}
    
    Session auto-expires at 15 minutes (INSTAGRAM_SESSION_EXPIRE_MINUTES).
    """
    try:
        # Check if account already exists for this user
        account = db.query(InstagramAccount).filter(
            InstagramAccount.user_id == user.id,
            InstagramAccount.account_username == req.account_username
        ).first()

        if not account:
            # Create new account record
            account = InstagramAccount(
                user_id=user.id,
                account_username=req.account_username,
                password_encrypted=encrypt(req.password),
                monitoring_status="running",
                session_started_at=datetime.utcnow()
            )
            db.add(account)
        else:
            # Update existing account
            account.password_encrypted = encrypt(req.password)
            account.monitoring_status = "running"
            account.session_started_at = datetime.utcnow()

        db.commit()
        db.refresh(account)

        # Launch background scraper task
        bg_tasks.add_task(
            start_scraping,
            account_id=account.id,
            username=req.account_username,
            password=req.password,
            user_id=user.id
        )

        return {
            "success": True,
            "message": "Monitoring started",
            "data": {
                "account_username": account.account_username,
                "monitoring_status": "running",
                "session_started_at": account.session_started_at
            }
        }

    except Exception as e:
        logger.error(f"Error starting monitor: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to start monitoring")


@router.post("/stop")
def monitor_stop(
    req: MonitorStartRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> dict:
    """
    POST /monitor/stop
    
    1. Find InstagramAccount for this user
    2. Update monitoring_status = "stopped"
    3. Call stop_scraping(account_id) to terminate Playwright
    4. Return {success, message, data: {}}
    """
    try:
        account = db.query(InstagramAccount).filter(
            InstagramAccount.user_id == user.id,
            InstagramAccount.account_username == req.account_username
        ).first()

        if not account:
            raise HTTPException(status_code=404, detail="Account not found")

        account.monitoring_status = "stopped"
        db.commit()

        # Stop background scraper
        stop_scraping(account.id)

        return {
            "success": True,
            "message": "Monitoring stopped",
            "data": {}
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error stopping monitor: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to stop monitoring")


@router.get("/status/{account_username}")
def monitor_status(
    account_username: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> dict:
    """
    GET /monitor/status/{account_username}
    
    Return current status:
    - account_username
    - monitoring_status (running/stopped)
    - session_started_at
    - elapsed_minutes
    - session_expires_at
    - posts_scraped (count of related posts)
    - comments_collected (count)
    - messages_collected (count)
    """
    try:
        account = db.query(InstagramAccount).filter(
            InstagramAccount.user_id == user.id,
            InstagramAccount.account_username == account_username
        ).first()

        if not account:
            raise HTTPException(status_code=404, detail="Account not found")

        # Calculate elapsed time and expiration
        elapsed_minutes = None
        session_expires_at = None
        if account.session_started_at:
            elapsed_minutes = int(
                (datetime.utcnow() - account.session_started_at).total_seconds() / 60
            )
            session_expires_at = account.session_started_at + timedelta(
                minutes=settings.INSTAGRAM_SESSION_EXPIRE_MINUTES
            )

        # Count collected content
        posts_scraped = db.query(Comment).join(
            Comment.__table__.outerjoin(
                db.query(Comment.post_id).join(
                    db.query(Comment.post_id).distinct()
                ).subquery()
            )
        ).count() if db.query(Comment).first() else 0

        posts_scraped = db.query(Comment).distinct(Comment.post_id).count()
        comments_collected = db.query(Comment).filter(
            Comment.post_id.in_(
                db.query(Comment.post_id).select_from(Comment).distinct()
            )
        ).count()
        messages_collected = db.query(Message).filter(
            Message.conversation_id.in_(
                db.query(Conversation.id).filter(
                    Conversation.participant.ilike(f"%{account_username}%")
                )
            )
        ).count()

        return {
            "success": True,
            "message": "Status retrieved",
            "data": {
                "account_username": account.account_username,
                "monitoring_status": account.monitoring_status,
                "session_started_at": account.session_started_at,
                "elapsed_minutes": elapsed_minutes,
                "session_expires_at": session_expires_at,
                "posts_scraped": posts_scraped,
                "comments_collected": comments_collected,
                "messages_collected": messages_collected
            }
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting status: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get status")
