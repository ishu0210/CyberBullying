# CyberShield AI - Phases 4-12 Implementation Guide

## Current Status
You now have:
- **Phases 0-3**: Foundation (models, auth, security, config)
- **Phase 4**: Monitoring routes + Playwright scraper
- **Phase 5**: Moderation service (toxic-bert)
- **Phase 6**: Severity assessment service
- **Phase 7**: Conversation risk service
- **Phase 8**: Offender tracking service
- **Phase 9**: Emergency email alerts (Resend API)
- **Phase 10**: WebSocket real-time events

## Integration Steps

### Step 1: Update main.py

Add these imports and register routes:

```python
from fastapi import FastAPI, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from app.database.base import init_db
from app.api.auth.routes import router as auth_router
from app.api.monitoring.routes import router as monitoring_router
from app.api.websocket import websocket_endpoint
from app.core.config import settings

app = FastAPI(title=settings.APP_NAME, version="1.0.0")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routes
app.include_router(auth_router, prefix="/api")
app.include_router(monitoring_router, prefix="/api")

# WebSocket
app.websocket("/ws")(websocket_endpoint)

@app.on_event("startup")
def startup():
    init_db()
    logger.info("CyberShield AI started")

@app.get("/health")
def health():
    return {"success": True, "message": "Running", "data": {}}
```

### Step 2: Create Content Collection Hook

Add to `backend/app/services/collector_service.py`:

```python
from app.models.content import Comment, Message, Conversation
from app.models.moderation import ModerationResult, Violation, Alert
from app.services.moderation_service import get_moderation_service
from app.services.severity_service import get_severity_service
from app.services.offender_tracking_service import get_offender_tracking_service
from app.services.emergency_service import get_emergency_service, EmergencyAlertPayload
from app.api.websocket import (
    broadcast_new_comment, broadcast_new_message, 
    broadcast_new_alert, broadcast_emergency
)

async def process_new_comment(db, comment_obj, user_id, account_username):
    """
    Called by scraper after adding Comment to DB.
    
    1. Classify comment text -> toxicity_score, category, confidence
    2. Assess severity
    3. Create ModerationResult
    4. If high severity:
       a. Record Violation
       b. Create Alert
       c. Update conversation risk
       d. Check offender level -> escalate if critical
    5. Broadcast via WebSocket
    """
    moderation_svc = get_moderation_service()
    severity_svc = get_severity_service()
    offender_svc = get_offender_tracking_service()
    emergency_svc = get_emergency_service()
    
    # Classify
    classification = moderation_svc.classify_text(comment_obj.content)
    
    # Assess severity
    prior_violations = db.query(Violation).filter(
        Violation.user_identifier == comment_obj.author
    ).count()
    
    severity_assessment = severity_svc.assess_severity(
        toxicity_score=classification.toxicity_score,
        is_threat="threat" in classification.category,
        prior_violations=prior_violations,
        category=classification.category
    )
    
    # Create ModerationResult
    moderation_result = ModerationResult(
        content_type="comment",
        content_id=comment_obj.id,
        toxicity_score=classification.toxicity_score,
        category=classification.category,
        severity=severity_assessment.level,
        confidence=classification.confidence
    )
    db.add(moderation_result)
    db.commit()
    
    # Record violation if toxic
    if severity_assessment.level != "safe":
        offender_svc.record_violation(
            db,
            user_identifier=comment_obj.author,
            violation_type=classification.category,
            severity=severity_assessment.level
        )
    
    # Create alert if high severity
    if severity_assessment.level in ["high", "critical"]:
        from app.models.moderation import Alert
        alert = Alert(
            user_id=user_id,
            alert_type=f"toxic_comment_{classification.category}",
            severity=severity_assessment.level,
            content_preview=comment_obj.content[:200]
        )
        db.add(alert)
        db.commit()
        
        # Broadcast alert
        await broadcast_new_alert(
            user_id, alert.id, alert.alert_type,
            alert.severity, alert.content_preview
        )
    
    # Check for emergency escalation
    if severity_assessment.level == "critical":
        offender_profile = offender_svc.calculate_offender_profile(
            db, comment_obj.author
        )
        
        if severity_assessment.score >= 80:
            emergency_svc.send_emergency_alert(
                db,
                EmergencyAlertPayload(
                    user_id=user_id,
                    incident_type=classification.category,
                    severity=severity_assessment.level,
                    severity_score=severity_assessment.score,
                    content_preview=comment_obj.content[:100],
                    violator_identifier=comment_obj.author,
                    violator_violation_count=offender_profile.total_violations
                )
            )
            
            # Broadcast emergency
            await broadcast_emergency(
                user_id, classification.category,
                severity_assessment.score, comment_obj.author,
                offender_profile.total_violations
            )
    
    # Broadcast comment
    await broadcast_new_comment(
        user_id, comment_obj.post_id, comment_obj.author,
        comment_obj.content, classification.toxicity_score
    )
```

## Architecture Patterns

### Clean Architecture Structure
```
backend/app/
├── api/              # Route handlers (thin, no business logic)
│   ├── auth/
│   ├── monitoring/
│   └── websocket.py
├── models/           # SQLAlchemy ORM models
├── schemas/          # Pydantic request/response schemas
├── services/         # Business logic (thick)
│   ├── moderation_service.py
│   ├── severity_service.py
│   ├── scraper_service.py
│   ├── conversation_risk_service.py
│   ├── offender_tracking_service.py
│   ├── emergency_service.py
│   └── collector_service.py  # NEW - orchestrates all processing
├── repositories/     # Data access (optional, queries go here)
├── core/            # Config, security, constants
└── database/        # DB connection, session management
```

### Type Hinting
All functions use complete type hints:
```python
def classify_text(self, text: str) -> ModerationClassification:
def calculate_severity(
    self,
    toxicity: float,
    is_threat: bool,
    violations: int
) -> SeverityAssessment:
```

### Dependency Injection
Services use global singletons:
```python
def get_moderation_service() -> ModerationService:
    global _moderation_service
    if _moderation_service is None:
        _moderation_service = ModerationService()
    return _moderation_service
```

Routes use FastAPI Depends:
```python
moderation = get_moderation_service()
classification = moderation.classify_text(text)
```

## What's Left

### Phase 11: Dashboard Analytics Routes
Create `backend/app/api/analytics/routes.py`:
- GET `/analytics/overview` → {total_alerts, total_violations, high_risk_conversations, critical_offenders}
- GET `/analytics/trends` → {daily_toxicity_trend, category_distribution, severity_distribution}

### Phase 12: Frontend Dashboard Pages
Implement in React + TypeScript:
- **Overview**: Metric cards (total alerts, critical incidents, high-risk conversations)
- **Analytics**: Recharts (line chart for trends, pie for categories, bar for severity)
- **Alerts**: Paginated alert list with severity badges, filtering
- **Conversations**: Risk-scored conversation list, detail view
- **Offenders**: Leaderboard of top violators with statistics
- **Emergency Center**: Emergency reports, history, actions taken

## Database Models Are Ready

All 11 models already exist:
1. User
2. InstagramAccount
3. Post
4. Comment
5. Message
6. Conversation
7. ModerationResult
8. Violation
9. Alert
10. EmergencyReport
11. EmailLog

## API Response Format
Standard across all endpoints:
```json
{
  "success": true,
  "message": "Success message",
  "data": { /* response data */ }
}
```

Errors use HTTP status codes + message:
```json
{
  "success": false,
  "message": "Error details",
  "data": {}
}
```

## Testing Locally

1. Start backend:
```bash
cd backend
pip install -r requirements.txt
python -m uvicorn main:app --reload
```

2. Start frontend:
```bash
cd frontend
npm install
npm run dev
```

3. Test monitoring:
```bash
curl -X POST http://localhost:8000/api/monitor/start \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "account_username": "test_account",
    "password": "test_password"
  }'
```

4. Test WebSocket (client side):
```javascript
const ws = new WebSocket('ws://localhost:8000/ws?token=' + token);
ws.onmessage = (event) => {
  const { event_type, data } = JSON.parse(event.data);
  console.log('Event:', event_type, data);
};
```

## Next: Create Frontend Hook

Create `frontend/src/hooks/useWebSocket.ts`:

```typescript
import { useEffect, useState, useCallback } from 'react';
import { useRouter } from 'next/navigation';

interface WebSocketEvent {
  event_type: string;
  timestamp: string;
  user_id: number;
  data: any;
}

export function useWebSocket(token: string | null) {
  const [isConnected, setIsConnected] = useState(false);
  const [events, setEvents] = useState<WebSocketEvent[]>([]);
  const router = useRouter();

  useEffect(() => {
    if (!token) return;

    const ws = new WebSocket(`ws://localhost:8000/ws?token=${token}`);

    ws.onopen = () => {
      console.log('WebSocket connected');
      setIsConnected(true);
    };

    ws.onmessage = (event) => {
      const data = JSON.parse(event.data);
      setEvents((prev) => [data, ...prev].slice(0, 50)); // Keep last 50

      // Handle specific event types
      switch (data.event_type) {
        case 'emergency_triggered':
          // Show emergency notification
          router.push('/dashboard/emergency');
          break;
        case 'new_alert':
          // Show alert toast
          break;
      }
    };

    ws.onclose = () => {
      setIsConnected(false);
    };

    return () => ws.close();
  }, [token]);

  return { isConnected, events };
}
```

## Production Considerations

1. **Task Queue**: Replace BackgroundTasks with Celery + Redis
2. **Database**: Switch to PostgreSQL (SQLite for dev only)
3. **Scraper**: Use Docker for Instagram scraping (avoid account blocks)
4. **ML Models**: Cache models on GPU, use quantization for faster inference
5. **Email**: Add retry logic for Resend API failures
6. **Rate Limiting**: Add per-user API rate limits
7. **Logging**: Use structured logging (JSON)
8. **Monitoring**: Add Sentry for error tracking, Prometheus metrics
