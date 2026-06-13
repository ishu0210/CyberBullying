from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, timedelta
from typing import List, Optional

from backend.database.base import get_db
from backend.api.auth.routes import get_current_user
from backend.models.user import User
from backend.models.instagram import InstagramAccount
from backend.models.content import Comment, Message, Conversation
from backend.models.moderation import ModerationResult, Violation, Alert, EmergencyReport
from backend.services.offender_tracking_service import get_offender_tracking_service
from backend.services.conversation_risk_service import get_conversation_risk_service
from backend.core.config import settings

router = APIRouter(prefix="", tags=["analytics"])

@router.get("/analytics/overview")
def get_analytics_overview(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> dict:
    """GET /api/analytics/overview - Fetch high-level dashboard KPIs"""
    try:
        # Accounts
        monitored_accounts = db.query(InstagramAccount).filter(InstagramAccount.user_id == user.id).count()

        # Alerts
        total_alerts = db.query(Alert).filter(Alert.user_id == user.id).count()
        critical_alerts = db.query(Alert).filter(Alert.user_id == user.id, Alert.severity == "critical").count()

        # Average toxicity score
        avg_tox_res = db.query(func.avg(ModerationResult.toxicity_score)).scalar()
        average_toxicity = round(float(avg_tox_res), 3) if avg_tox_res is not None else 0.0

        # Violations (violations table has no user_id, but we track overall offenders)
        total_violations = db.query(Violation).count()
        critical_violations = db.query(Violation).filter(Violation.severity == "critical").count()

        # High risk conversations
        high_risk_conversations = db.query(Conversation).filter(Conversation.risk_score >= 50.0).count()

        # Critical offenders
        offender_svc = get_offender_tracking_service()
        top_offenders = offender_svc.get_top_offenders(db, limit=100)
        critical_offenders = sum(1 for profile in top_offenders if profile.offender_level == "critical")

        return {
            "success": True,
            "message": "Overview analytics retrieved",
            "data": {
                "total_alerts": total_alerts,
                "critical_alerts": critical_alerts,
                "total_violations": total_violations,
                "critical_violations": critical_violations,
                "high_risk_conversations": high_risk_conversations,
                "critical_offenders": critical_offenders,
                "average_toxicity": average_toxicity,
                "monitored_accounts": monitored_accounts
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch overview: {str(e)}")


@router.get("/analytics/trends")
def get_analytics_trends(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> dict:
    """GET /api/analytics/trends - Fetch charts trend data"""
    try:
        # 30-day toxicity trend
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=30)
        
        # Query average toxicity per day
        # ModerationResult has created_at
        trend_query = db.query(
            func.date(ModerationResult.created_at).label('date'),
            func.avg(ModerationResult.toxicity_score).label('avg_toxicity')
        ).filter(
            ModerationResult.created_at >= start_date
        ).group_by(
            func.date(ModerationResult.created_at)
        ).order_by(
            func.date(ModerationResult.created_at)
        ).all()

        toxicity_trend = []
        # Fill in missing days
        date_map = {str(q.date): round(float(q.avg_toxicity), 3) for q in trend_query}
        curr = start_date
        while curr <= end_date:
            date_str = curr.strftime("%Y-%m-%d")
            toxicity_trend.append({
                "date": date_str,
                "value": date_map.get(date_str, 0.0)
            })
            curr += timedelta(days=1)

        # Category distribution
        cat_query = db.query(
            ModerationResult.category,
            func.count(ModerationResult.id)
        ).filter(
            ModerationResult.category != "safe"
        ).group_by(
            ModerationResult.category
        ).all()

        total_toxic_count = sum(c[1] for c in cat_query)
        category_distribution = []
        for cat, count in cat_query:
            pct = round((count / total_toxic_count) * 100, 1) if total_toxic_count > 0 else 0.0
            category_distribution.append({
                "category": cat,
                "count": count,
                "percentage": pct
            })

        # Severity distribution
        sev_query = db.query(
            ModerationResult.severity,
            func.count(ModerationResult.id)
        ).group_by(
            ModerationResult.severity
        ).all()

        total_results_count = sum(c[1] for c in sev_query)
        severity_distribution = []
        for sev, count in sev_query:
            pct = round((count / total_results_count) * 100, 1) if total_results_count > 0 else 0.0
            severity_distribution.append({
                "severity": sev,
                "count": count,
                "percentage": pct
            })

        # Top Offenders
        offender_svc = get_offender_tracking_service()
        top_profiles = offender_svc.get_top_offenders(db, limit=5)
        top_violators = [profile.__dict__ for profile in top_profiles]

        return {
            "success": True,
            "message": "Trend data retrieved",
            "data": {
                "toxicity_trend": toxicity_trend,
                "category_distribution": category_distribution,
                "severity_distribution": severity_distribution,
                "top_violators": top_violators
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch trends: {str(e)}")


@router.get("/alerts")
def get_alerts(
    page: int = Query(1, ge=1),
    limit: int = Query(10, ge=1, le=100),
    severity: Optional[str] = Query(None),
    status: Optional[str] = Query(None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> dict:
    """GET /api/alerts - List paginated alerts for user with filtering"""
    try:
        query = db.query(Alert).filter(Alert.user_id == user.id)

        if severity:
            severities = [s.strip().lower() for s in severity.split(",") if s.strip()]
            if severities:
                query = query.filter(Alert.severity.in_(severities))
        
        if status:
            statuses = [s.strip().lower() for s in status.split(",") if s.strip()]
            if statuses:
                query = query.filter(Alert.status.in_(statuses))

        total = query.count()
        unread_count = db.query(Alert).filter(Alert.user_id == user.id, Alert.status == "unread").count()

        alerts = query.order_by(Alert.created_at.desc()).offset((page - 1) * limit).limit(limit).all()

        return {
            "success": True,
            "message": "Alerts list retrieved",
            "data": {
                "alerts": [
                    {
                        "id": a.id,
                        "user_id": a.user_id,
                        "alert_type": a.alert_type,
                        "severity": a.severity,
                        "content_preview": a.content_preview,
                        "status": a.status,
                        "created_at": a.created_at
                    }
                    for a in alerts
                ],
                "total": total,
                "unread_count": unread_count
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch alerts: {str(e)}")


@router.post("/alerts/{id}/acknowledge")
def acknowledge_alert(
    id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> dict:
    """POST /api/alerts/{id}/acknowledge - Mark alert as acknowledged"""
    try:
        alert = db.query(Alert).filter(Alert.id == id, Alert.user_id == user.id).first()
        if not alert:
            raise HTTPException(status_code=404, detail="Alert not found")
        
        alert.status = "acknowledged"
        db.commit()
        
        return {
            "success": True,
            "message": "Alert acknowledged",
            "data": {}
        }
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to acknowledge alert: {str(e)}")


@router.get("/conversations")
def get_conversations(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> dict:
    """GET /api/conversations - List monitored conversations with risk scores"""
    try:
        risk_svc = get_conversation_risk_service()
        # Recalculate/fetch metrics for all conversations
        convo_risks = risk_svc.bulk_calculate_risks(db, user.id)

        conversations = db.query(Conversation).order_by(Conversation.risk_score.desc()).all()
        convo_list = []
        high_risk_count = 0

        for convo in conversations:
            risk_lvl = "safe"
            if convo.risk_score >= 75.0:
                risk_lvl = "critical"
                high_risk_count += 1
            elif convo.risk_score >= 50.0:
                risk_lvl = "high"
                high_risk_count += 1
            elif convo.risk_score >= 25.0:
                risk_lvl = "moderate"
            
            # Find last message
            last_msg = db.query(Message).filter(Message.conversation_id == convo.id).order_by(Message.timestamp.desc()).first()
            last_msg_time = last_msg.timestamp if last_msg else None

            convo_list.append({
                "conversation_id": convo.id,
                "participant": convo.participant,
                "total_messages": convo.message_count,
                "flagged_messages": convo.flagged_count,
                "flagged_percentage": round((convo.flagged_count / convo.message_count * 100), 1) if convo.message_count > 0 else 0.0,
                "average_toxicity": round(convo.risk_score / 100, 3), # Proxy logic
                "max_toxicity": round(convo.risk_score / 100, 3),
                "risk_score": convo.risk_score,
                "risk_level": risk_lvl,
                "last_message_at": last_msg_time
            })

        return {
            "success": True,
            "message": "Conversations retrieved",
            "data": {
                "conversations": convo_list,
                "total": len(convo_list),
                "high_risk_count": high_risk_count
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch conversations: {str(e)}")


@router.get("/conversations/{id}")
def get_conversation_detail(
    id: int,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> dict:
    """GET /api/conversations/{id} - Get message history and moderation details"""
    try:
        convo = db.query(Conversation).filter(Conversation.id == id).first()
        if not convo:
            raise HTTPException(status_code=404, detail="Conversation not found")

        risk_svc = get_conversation_risk_service()
        metrics = risk_svc.calculate_conversation_risk(db, id)

        messages = db.query(Message).filter(Message.conversation_id == id).order_by(Message.timestamp.asc()).all()
        
        # Get moderation results
        message_ids = [m.id for m in messages]
        moderation_results = db.query(ModerationResult).filter(
            ModerationResult.content_type == "message",
            ModerationResult.content_id.in_(message_ids)
        ).all() if message_ids else []

        mod_map = {res.content_id: res for res in moderation_results}

        formatted_messages = []
        for m in messages:
            mod = mod_map.get(m.id)
            formatted_messages.append({
                "id": m.id,
                "conversation_id": m.conversation_id,
                "sender": m.sender,
                "receiver": m.receiver,
                "content": m.content,
                "timestamp": m.timestamp,
                "moderation": {
                    "toxicity_score": mod.toxicity_score,
                    "category": mod.category,
                    "severity": mod.severity,
                    "confidence": mod.confidence
                } if mod else None
            })

        risk_lvl = "safe"
        if convo.risk_score >= 75.0:
            risk_lvl = "critical"
        elif convo.risk_score >= 50.0:
            risk_lvl = "high"
        elif convo.risk_score >= 25.0:
            risk_lvl = "moderate"

        return {
            "success": True,
            "message": "Conversation detail retrieved",
            "data": {
                "metrics": {
                    "conversation_id": convo.id,
                    "participant": convo.participant,
                    "total_messages": convo.message_count,
                    "flagged_messages": convo.flagged_count,
                    "flagged_percentage": round((convo.flagged_count / convo.message_count * 100), 1) if convo.message_count > 0 else 0.0,
                    "average_toxicity": metrics.average_toxicity if metrics else 0.0,
                    "max_toxicity": metrics.max_toxicity if metrics else 0.0,
                    "risk_score": convo.risk_score,
                    "risk_level": risk_lvl,
                    "last_message_at": messages[-1].timestamp if messages else None
                },
                "messages": formatted_messages
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch conversation details: {str(e)}")


@router.get("/offenders")
def get_offenders(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> dict:
    """GET /api/offenders - List top offenders"""
    try:
        offender_svc = get_offender_tracking_service()
        profiles = offender_svc.get_top_offenders(db, limit=50)

        critical_count = sum(1 for p in profiles if p.offender_level == "critical")

        return {
            "success": True,
            "message": "Offenders leaderboard retrieved",
            "data": {
                "offenders": [p.__dict__ for p in profiles],
                "total": len(profiles),
                "critical_count": critical_count
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch offenders: {str(e)}")


@router.get("/emergency")
def get_emergency_reports(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> dict:
    """GET /api/emergency - Fetch emergency reports for user"""
    try:
        reports = db.query(EmergencyReport).filter(EmergencyReport.user_id == user.id).order_by(EmergencyReport.created_at.desc()).all()
        critical_count = sum(1 for r in reports if r.severity == "critical")

        return {
            "success": True,
            "message": "Emergency reports retrieved",
            "data": {
                "reports": [
                    {
                        "id": r.id,
                        "user_id": r.user_id,
                        "risk_score": r.risk_score,
                        "severity": r.severity,
                        "report_data": r.report_data,
                        "created_at": r.created_at
                    }
                    for r in reports
                ],
                "total": len(reports),
                "critical_count": critical_count
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch emergency reports: {str(e)}")
